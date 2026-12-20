import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from catalog import index, matcher
from sync import DATA, read, refresh, sync, validate, write


class Integrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = read(DATA/'models.json')['rows']
        cls.eci = read(DATA/'eci.json')['rows']

    def test_preserve_ambiguity(self):
        models, shards = index(self.catalog)
        self.assertEqual(len(models), sum(map(len, shards.values())))
        self.assertEqual(len({m['id'] for m in models}), len(self.catalog))
        match = matcher(models)
        self.assertIsNone(match(dict(name='Magistral Small 1.1', org='Mistral AI')))
        first = next(m for m in models if m['name'] == 'GPT-4o')
        self.assertEqual(first['id'], match(dict(name='GPT 4o', org='OpenAI')))
        self.assertIsNone(match(dict(name='GPT 4o (high)', org='OpenAI')))
        self.assertIsNone(match(dict(name='GPT 4o', org='')))
        self.assertIsNone(match(dict(name='GPT 4o', org='Google')))

    def test_input_is_not_a_score(self):
        for r in self.eci:
            self.assertEqual(set(r['scores']) - {'ECI'}, set(r['runs']))
            for task, run in r['runs'].items():
                self.assertEqual(run['version'], r['inputs'][task][0])

    def test_truncation_and_duplicate(self):
        for rows in (self.eci[:10], self.eci + self.eci[:1], []):
            with self.assertRaises(ValueError):
                validate('eci', rows, self.eci)

    def test_nonfinite(self):
        rows = json.loads(json.dumps(self.eci))
        rows[0]['scores']['ECI'] = float('nan')
        with self.assertRaises(ValueError):
            validate('eci', rows)

    def test_no_rewrite_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            old = read(DATA/'eci.json')
            path = folder/'eci.json'
            write(path, old)
            stamp = path.stat().st_mtime_ns
            with patch('sync.acquire', return_value=(old['rows'], old['upstream'], old['version'])):
                self.assertEqual(sync('eci', folder)['status'], 'same')
                self.assertEqual(stamp, path.stat().st_mtime_ns)
            with patch('sync.acquire', return_value=(old['rows'][:-1], old['upstream'], old['version'])):
                self.assertEqual(sync('eci', folder)['status'], 'changed')
                self.assertTrue((folder/'history/eci'/(old['revision']+'.json.gz')).is_file())

    def test_network_failure_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            old = read(DATA/'eci.json')
            write(folder/'eci.json', old)
            with patch('sync.acquire', side_effect=[TimeoutError(), ([], None, ''), OSError(), OSError(),
                                                   (read(DATA/'usage.json')['rows'], None, 'v1')]):
                refresh(folder)
            self.assertEqual(read(folder/'eci.json'), old)
            self.assertEqual(read(folder/'checks.json')['usage']['status'], 'changed')
            self.assertEqual(read(folder/'checks.json')['eci']['status'], 'failed')

    def test_openrouter_windows(self):
        data = read(DATA/'openrouter-public.json')
        for period in ('day', 'week', 'month'):
            self.assertEqual(len(data[period]), 10)
        self.assertEqual(data['source'], 'https://openrouter.ai/rankings')
