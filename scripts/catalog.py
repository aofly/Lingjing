"""Official model registry + optional platform observations → SQLite → static distribution."""
import argparse
import epoch
import json
import math
import re
import sqlite3
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://openrouter.ai/api/v1/models'
SNAPSHOT = ROOT / 'data/snapshot.jsonl'
PUBLIC = ROOT / 'public'
PROVIDERS = {'amazon': 'Amazon', 'qwen': 'Qwen', 'gryphe': 'Gryphe',
             'rekaai': 'Reka', 'bytedance-seed': 'ByteDance', 'moonshotai': 'Moonshot AI'}
METRICS = {'score': 'intelligence', 'coding': 'coding_agent', 'languages': 'multilingual',
           'engineering': 'engineering', 'finance': 'finance_and_accounting', 'legal': 'legal'}
MODES = {'text', 'image', 'video', 'audio', 'file'}


def normalize(raw, day):
    key = raw['id']
    if key.startswith(('~', 'openrouter/', 'typesafe/jev-router', 'nvidia/switchyard')) or ':' in key:
        return
    if raw.get('expiration_date') and raw['expiration_date'] <= day:
        return
    prefix = key.split('/')[0]
    author, _, name = raw['name'].rpartition(': ')
    arch, rates = raw['architecture'], raw['pricing']
    params = raw['supported_parameters']
    aa = (raw.get('benchmarks') or {}).get('artificial_analysis') or {}
    request = float(rates.get('request', 0))
    def price(field):
        per_token = Decimal(rates[field])
        return None if request and not per_token else float(per_token * 1000000)
    return dict(
        id=key, name=name, provider=PROVIDERS.get(prefix, author or prefix),
        date=datetime.fromtimestamp(raw['created'], timezone.utc).date().isoformat(),
        expiry=raw.get('expiration_date'), inputs=sorted(arch['input_modalities']),
        outputs=sorted(arch['output_modalities']), open=raw['is_open_weight'],
        reasoning='reasoning' in params, tools='tools' in params,
        structured='structured_outputs' in params,
        context=raw['context_length'], limit=raw['top_provider'].get('max_completion_tokens'),
        input=price('prompt'), output=price('completion'), request=request or None,
        variable=bool(rates.get('overrides')),
        **{field: aa.get(source + '_index') for field, source in METRICS.items()})


def validate(rows, day):
    ids = set()
    for m in rows:
        key = m['id']
        if key in ids or not re.fullmatch(r'[\w.-]+/[\w.-]+', key) or '..' in key:
            raise ValueError(f'Duplicate or invalid model ID: {key}')
        ids.add(key)
        if not (m['name'] and m['provider'] and m['context'] > 0 and
                date.fromisoformat(m['date']) <= date.fromisoformat(day)):
            raise ValueError(f'Invalid metadata: {key}')
        for mod in ['inputs', 'outputs']:
            if not m[mod] or not set(m[mod]) <= MODES:
                raise ValueError(f'Check new modality: {key} {m[mod]}')
        for field in [*METRICS, 'input', 'output', 'request', 'limit']:
            value = m[field]
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError(f'Invalid {field}: {key}')
        for field in ['open','reasoning','tools','structured','variable']:
            if type(m[field]) is not bool:
                raise ValueError(f'Invalid flag {field}: {key}')
        if not m['request'] and None in (m['input'], m['output']):
            raise ValueError(f'Missing pricing: {key}')


def fetch(raw):
    day = datetime.now(timezone.utc).date().isoformat()
    rows = [m for rec in raw['data'] if (m := normalize(rec, day))]
    validate(rows, day)
    previous = len(SNAPSHOT.read_text().splitlines()) - 1 if SNAPSHOT.exists() else 0
    if len(rows) < max(100, previous * .9) or sum(m['score'] is not None for m in rows) < 10:
        raise ValueError('Unexpected coverage loss. Review upstream before refreshing.')
    lines = [dict(date=day, source=SOURCE), *sorted(rows, key=lambda r: r['id'])]
    SNAPSHOT.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in lines))


REGISTRY = ROOT / 'data/registry.jsonl'
DOMAINS = {'text', 'image', 'audio', 'video', 'science'}


def assemble(profiles, snapshot):
    """Stable editorial records own identity. Market observations are optional."""
    observations = {m['id']: m for m in snapshot}
    records = []
    used, mappings = set(), set()
    for item in profiles:
        key, link = item['id'], item.get('route')
        if not re.fullmatch(r'[\w.-]+/[\w.-]+', key) or '..' in key or key in used:
            raise ValueError(f'Duplicate or unsafe model ID: {key}')
        used.add(key)
        if not all(item[k] for k in ('provider', 'family', 'name', 'description', 'tags')):
            raise ValueError(f'Incomplete profile: {key}')
        if item['domain'] not in DOMAINS or not item['official'].startswith('https://'):
            raise ValueError(f'Invalid domain or source: {key}')
        if item['released']:
            if not item['event'] or date.fromisoformat(item['released']) > date.today():
                raise ValueError(f'Check official event: {key}')
        if item.get('dateSource') and not item['dateSource'].startswith('https://'):
            raise ValueError(f'Invalid date source: {key}')
        if link:
            if link in mappings:
                raise ValueError(f'Duplicate mapping: {link}')
            mappings.add(link)
        elif not item.get('inputs') or not item.get('outputs'):
            raise ValueError(f'Missing input/output modes: {key}')
        observed = observations.pop(link, None)
        records.append(combine(item, observed))
    for key, row in observations.items():
        if key in used:
            raise ValueError(f'New route conflicts with registry, review mapping: {key}')
        output = next((v for v in row['outputs'] if v != 'text'), 'text')
        records.append(combine(dict(id=key, name=row['name'], provider=row['provider'],
            family=None, released=None, event=None, domain=output, tags=[], route=key,
            official=None, description=None), row))
    return records


def combine(profile, observed):
    missing = dict.fromkeys([*METRICS, 'context', 'input', 'output', 'request', 'limit',
                             'expiry', 'reasoning', 'structured', 'tools', 'variable', 'open',
                             'date', 'dateSource', 'route'])
    result = {**missing, 'inputs': [], 'outputs': [], **(observed or {}), **profile}
    result['listed'] = result.pop('date')
    return result


def build():
    meta, *rows = map(json.loads, SNAPSHOT.read_text().splitlines())
    validate(rows, meta['date'])
    if not rows or meta['source'] != SOURCE:
        raise ValueError('Invalid snapshot')
    profiles = list(map(json.loads, REGISTRY.read_text().splitlines()))
    selected = json.loads((ROOT/'data/flagships.json').read_text())
    as_of = date.fromisoformat(selected['asOf'])
    official = {m['id']: m for m in profiles}
    if as_of > date.today() or len(set(selected['brands'].values())) != len(selected['brands']):
        raise ValueError('Invalid flagship selection')
    for key in selected['brands'].values():
        item = official.get(key)
        if not item or item['domain'] != 'text' or not item['released'] or date.fromisoformat(item['released']) > as_of:
            raise ValueError(f'Check flagship profile and selection date: {key}')
    rows = assemble(profiles, rows)
    cohort = json.loads(epoch.FILE.read_text())
    epoch.validate(cohort)
    linked = {m['id']: m['brand'] for m in cohort['models']}
    for brand, key in selected['brands'].items():
        if linked.get(key, brand) != brand or brand not in linked.values():
            raise ValueError(f'Check flagship brand: {brand}')
    # Epoch records survive even if a platform delists the corresponding route.
    existing = {r['id'] for r in rows}
    for m in cohort['models']:
        if m['id'] not in existing:
            rows.append(combine(dict(id=m['id'], name=m['name'], provider=m['org'] or m['brand'],
                family=m['series'], released=None, event=None, domain='text', tags=[],
                official=None, description=None, open=m['open']), None))
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE epoch_metadata(record TEXT)')
        db.execute('INSERT INTO epoch_metadata VALUES (?)', (json.dumps({k:v for k,v in cohort.items() if k != 'models'}),))
        db.execute("""CREATE TABLE epoch(
            record TEXT NOT NULL CHECK(json_valid(record)),
            id TEXT GENERATED ALWAYS AS (record ->> 'id') UNIQUE REFERENCES models(id),
            model_date TEXT GENERATED ALWAYS AS (record ->> 'date'),
            eci REAL GENERATED ALWAYS AS (record ->> 'eci'))""")
        db.executemany('INSERT INTO epoch(record) VALUES (?)', [(json.dumps(m),) for m in cohort['models']])
        db.execute('CREATE TABLE metadata (platform_date TEXT, platform_source TEXT)')
        db.execute('INSERT INTO metadata VALUES (:date,:source)', meta)
        db.execute("""CREATE TABLE models (
            record TEXT NOT NULL CHECK(json_valid(record)),
            id TEXT GENERATED ALWAYS AS (record ->> 'id') UNIQUE,
            provider TEXT GENERATED ALWAYS AS (record ->> 'provider'),
            name TEXT GENERATED ALWAYS AS (record ->> 'name'),
            family TEXT GENERATED ALWAYS AS (record ->> 'family'),
            released TEXT GENERATED ALWAYS AS (record ->> 'released'),
            official TEXT GENERATED ALWAYS AS (record ->> 'official'),
            listed TEXT GENERATED ALWAYS AS (record ->> 'listed'),
            input_usd REAL GENERATED ALWAYS AS (record ->> 'input'),
            output_usd REAL GENERATED ALWAYS AS (record ->> 'output'),
            intelligence REAL GENERATED ALWAYS AS (record ->> 'score')
        )""")
        db.executemany('INSERT INTO models(record) VALUES (?)', [(json.dumps(m),) for m in rows])
        ordered = db.execute('SELECT record FROM models ORDER BY official IS NULL, released DESC, listed DESC, id')
        payload = dict(schemaVersion=3, platform=meta, models=[json.loads(row[0]) for row in ordered])
        with sqlite3.connect(PUBLIC / 'catalog.sqlite') as dest:
            db.commit()
            db.backup(dest)
    (ROOT / 'data/export/models.json').write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(meta['date'], len(rows), 'models,', len({m['provider'] for m in rows}), 'providers')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['build', 'fetch'])
    parser.add_argument('--fixture', type=Path)
    args = parser.parse_args()
    if args.command == 'fetch':
        if args.fixture:
            fetch(json.loads(args.fixture.read_text()))
        else:
            with urlopen(Request(SOURCE, headers={'User-Agent': 'Lingjing/1.0'}), timeout=45) as response:
                fetch(json.load(response))
    build()
