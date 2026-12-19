"""OpenRouter → validated snapshot → SQLite → static distribution."""
import argparse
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


def build():
    meta, *rows = map(json.loads, SNAPSHOT.read_text().splitlines())
    validate(rows, meta['date'])
    if not rows or meta['source'] != SOURCE:
        raise ValueError('Invalid snapshot')
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE metadata (date TEXT, source TEXT)')
        db.execute('INSERT INTO metadata VALUES (:date,:source)', meta)
        db.execute("""CREATE TABLE models (
            record TEXT NOT NULL CHECK(json_valid(record)),
            id TEXT GENERATED ALWAYS AS (record ->> 'id') UNIQUE,
            provider TEXT GENERATED ALWAYS AS (record ->> 'provider'),
            name TEXT GENERATED ALWAYS AS (record ->> 'name'),
            listed TEXT GENERATED ALWAYS AS (record ->> 'date'),
            input_usd REAL GENERATED ALWAYS AS (record ->> 'input'),
            output_usd REAL GENERATED ALWAYS AS (record ->> 'output'),
            intelligence REAL GENERATED ALWAYS AS (record ->> 'score')
        )""")
        db.executemany('INSERT INTO models(record) VALUES (?)', [(json.dumps(m),) for m in rows])
        ordered = db.execute('SELECT record FROM models ORDER BY listed DESC, id')
        payload = dict(**meta, models=[json.loads(row[0]) for row in ordered])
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
