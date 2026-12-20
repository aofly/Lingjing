import json
import unittest
from copy import deepcopy

from epoch import FILE, TESTS, identity, validate


class EpochTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads(FILE.read_text())

    def test_snapshot(self):
        validate(self.snapshot)
        self.assertEqual({k: list(v) for k, v in TESTS.items()}, self.snapshot['tests'])
        self.assertGreater(len(self.snapshot['models']), 200)
        self.assertNotEqual(TESTS['math'], TESTS['tier4'])
        for key in TESTS:
            self.assertTrue(any(key in row['runs'] for row in self.snapshot['models']))

    def test_no_imputation_or_aliasing(self):
        records = {row['name']: row for row in self.snapshot['models']}
        self.assertEqual(records['GPT-5']['eci'], 150)
        self.assertEqual(records['Claude 3.5 Sonnet']['eci'], 130)
        self.assertIsNone(records['GPT-5']['ci'])
        self.assertNotEqual(records['GPT-4o (May 2024)']['id'], records['GPT-4o (Aug 2024)']['id'])
        self.assertEqual(identity('Gemma 7B', 'Google DeepMind')['series'], 'Gemma')
        self.assertEqual(identity('DeepSeek-R1', 'DeepSeek')['series'], 'DeepSeek R')

    def test_broken_observations_rejected(self):
        for k, value in [('eci', float('inf')), ('ci', [200, 100]), ('date', '2999-12-31')]:
            snapshot = deepcopy(self.snapshot)
            snapshot['models'][0][k] = value
            with self.assertRaises(ValueError):
                validate(snapshot)
        for bad in [float('nan'), -0.01, 1.01]:
            snapshot = deepcopy(self.snapshot)
            run = next(r['runs']['gpqa'] for r in snapshot['models'] if 'gpqa' in r['runs'])
            run['mean'] = bad
            with self.assertRaises(ValueError):
                validate(snapshot)

    def test_loss_of_a_single_test_blocks_refresh(self):
        snapshot = deepcopy(self.snapshot)
        for row in snapshot['models']:
            row['runs'].pop('tier4', None)
        with self.assertRaises(ValueError):
            validate(snapshot, self.snapshot)

    def test_repeated_run_or_future_test_rejected(self):
        for duplicate in [False, True]:
            payload = deepcopy(self.snapshot)
            a, b, *_ = [r['runs']['gpqa'] for r in payload['models'] if 'gpqa' in r['runs']]
            if duplicate:
                b['id'] = a['id']
            else:
                b['started'] = '2999-01-01T00:00:00Z'
            with self.assertRaises(ValueError):
                validate(payload)

    def test_history_distinguishes_coverage_and_rescoring(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from epoch import track_snapshot
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'history.jsonl'
            track_snapshot(self.snapshot, path=path)
            track_snapshot(self.snapshot, self.snapshot, path)
            new = deepcopy(self.snapshot)
            new['sha256'] = 'a' * 64
            new['models'].pop()
            new['models'][0]['eci'] += 1
            new['models'][0]['runs'].clear()
            track_snapshot(new, self.snapshot, path)
            first, second = map(json.loads, path.read_text().splitlines())
            self.assertIsNone(first['changes'])
            self.assertEqual(second['changes'], dict(added=0, removed=1, revisedECI=1, revisedRuns=1))
