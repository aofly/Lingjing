import json
import unittest
from copy import deepcopy

from catalog import REGISTRY, assemble, SNAPSHOT, normalize, validate


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.meta, *self.rows = map(json.loads, SNAPSHOT.read_text().splitlines())
        self.day = self.meta['date']
        self.raw = dict(id='acme/m', name='Acme: M', architecture=dict(
            input_modalities=['text'], output_modalities=['text']),
            supported_parameters=['tools'], pricing={'prompt':'0.0000001','completion':'0.000003'},
            is_open_weight=True, created=1700000000, context_length=128000, top_provider={})

    def test_snapshot(self):
        validate(self.rows, self.day)
        self.assertGreater(len(self.rows), 100)
        self.assertTrue(any(m['score'] is not None for m in self.rows))
        self.assertTrue(any('image' in m['outputs'] for m in self.rows))

    def test_duplicate_and_invalid_values(self):
        m = deepcopy(self.rows[0])
        with self.assertRaises(ValueError):
            validate([m,m], self.day)
        for k,v in [('input', -1), ('output', float('nan')), ('id','../escape'),
                    ('outputs', []), ('date','9999-01-01'), ('open', None)]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                validate([{**m, k:v}], self.day)

    def test_router_exclusions(self):
        for key in ['openrouter/auto', 'acme/m:batch', 'acme/m:free', '~acme/latest']:
            self.assertIsNone(normalize(dict(self.raw, id=key), self.day))
        self.assertIsNone(normalize(dict(self.raw, expiration_date=self.day), self.day))

    def test_price_and_missing_benchmark(self):
        m = normalize(self.raw, self.day)
        self.assertEqual((m['input'],m['output']), (0.1,3))
        self.assertIsNone(m['score'])
        self.assertEqual(m['provider'], 'Acme')
        self.assertTrue(m['tools'])
        self.raw['pricing'] = {'prompt':'0', 'completion':'0', 'request':'0.1'}
        m = normalize(self.raw, self.day)
        self.assertEqual((m['input'],m['output'],m['request']), (None,None,.1))

    def test_official_registry_survives_without_market_feed(self):
        profiles = list(map(json.loads, REGISTRY.read_text().splitlines()))
        independent = assemble(profiles, [])
        self.assertEqual(len(independent), len(profiles))
        self.assertTrue(all(m['listed'] is None and m['input'] is None for m in independent))
        self.assertTrue({'image','video','audio','science','text'} <= {m['domain'] for m in independent})
        self.assertTrue(all(m['official'].startswith('https://') for m in independent))

    def test_explicit_mapping_does_not_replace_official_fields(self):
        p = json.loads(REGISTRY.read_text().splitlines()[0])
        p['route'] = 'acme/m'
        row = normalize(self.raw, self.day)
        merged, = assemble([p], [row])
        self.assertEqual(merged['id'], p['id'])
        self.assertEqual(merged['name'], p['name'])
        self.assertEqual(merged['released'], p['released'])
        self.assertEqual(merged['listed'], row['date'])
        self.assertEqual(merged['input'], .1)
        other, = assemble([], [row])
        self.assertIsNone(other['released'])
        with self.assertRaises(ValueError):
            assemble([p, dict(p, id='other/id')], [row])
        with self.assertRaises(ValueError):
            assemble([dict(p, official='')], [row])

    def test_platform_history_changes_only_on_new_content(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from catalog import record_platform
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'platform-history.jsonl'
            record_platform(self.rows, self.day, [], path)
            record_platform(self.rows[::-1], self.day, self.rows, path)
            changed = deepcopy(self.rows[1:])
            changed[0]['open'] = not changed[0]['open']
            changed[1]['input'] = 1 if changed[1]['input'] != 1 else 2
            record_platform(changed, self.day, self.rows, path)
            baseline, revision = map(json.loads, path.read_text().splitlines())
            self.assertIsNone(baseline['changes'])
            self.assertEqual(revision['changes']['removed'], [self.rows[0]['id']])
            self.assertEqual(revision['changes']['weights'], [changed[0]['id']])
            self.assertEqual(revision['changes']['prices'], [changed[1]['id']])
            with self.assertRaises(ValueError):
                record_platform(changed, self.day, self.rows, path)

    def test_partial_coverage_and_rollback(self):
        from catalog import check_refresh
        with self.assertRaises(ValueError):
            check_refresh(self.rows, '2001-01-01', self.rows, self.day)
        with self.assertRaises(ValueError):
            check_refresh([dict(r, coding=None) for r in self.rows], self.day, self.rows, self.day)

    def test_navigation_and_disputed_weights(self):
        from catalog import identify
        entry = dict(brand='Anthropic', series='Claude Opus', open=False)
        model = dict(id='anthropic/example', family=None, open=True, official=None)
        identify(model, entry)
        self.assertEqual(model['family'], 'Claude')
        self.assertEqual(model['series'], 'Claude Opus')
        self.assertTrue(model['weightConflict'])
        self.assertTrue(model['open'])
        with self.assertRaises(ValueError):
            identify(dict(model, brand='Other'), entry)
