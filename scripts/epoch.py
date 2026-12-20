"""Repackage Epoch AI's ECI cohort and matching first-party runs, CC BY 4.0."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import zipfile
from datetime import datetime, timezone, date
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parents[1] / 'data'
FILE = DATA / 'export/epoch.json'
SOURCE = 'https://epoch.ai/data/benchmark_data.zip'
# A change of tier, version or scorer requires a different series.
TESTS = {
    'gpqa': ('GPQA diamond', 'gpqa_diamond'),
    'otis': ('OTIS Mock AIME 2024-2025', 'otis_mock_aime_2024_2025'),
    'facts': ('SimpleQA Verified', 'simpleqa_verified'),
    'math': ('FrontierMath-Tiers-1-3-v2-Private', 'frontiermath_tiers_1_3_v2'),
    'tier4': ('FrontierMath-Tier-4-v2-Private', 'frontiermath_tier_4_v2'),
    'code': ('MirrorCode', 'mirrorcode'),
    'chess': ('Chess Puzzles', 'chess_puzzles'),
}
# Brand groups are for navigation. Keep original organization credits separately.
BRANDS = {
    'Google DeepMind': 'Google', 'Alibaba': 'Qwen', 'Meta AI': 'Meta',
    'Moonshot': 'Kimi', 'Z.ai (Zhipu AI)': 'Z.ai', 'Microsoft Research': 'Microsoft',
    'Technology Innovation Institute': 'TII', 'Hugging Face': 'BigCode',
    'Cerebras Systems': 'Cerebras', 'Prime Intellect': 'Prime Intellect',
}
ALIASES = {'palm': 'Google', 'qwen': 'Qwen', 'codeqwen': 'Qwen', 'yi-': '01.AI',
           'deepseek': 'DeepSeek', 'internlm': 'InternLM', 'vicuna': 'LMSYS',
           'chatglm': 'Z.ai', 'open_llama': 'OpenLM', 'redpajama': 'Together AI'}
ICONS = {'Anthropic': 'claude', 'Kimi': 'kimi', 'Meta': 'meta', 'xAI': 'grok',
         'Google': 'gemini', 'Tencent': 'hunyuan', 'Mistral AI': 'mistral',
         'Amazon': 'aws', 'Together AI': 'together', 'Z.ai': 'zai', 'ByteDance': 'doubao', 'Stability AI': 'stability',
         '01.AI': 'yi'}


def identity(name, org):
    author = org.partition(',')[0]
    lower = name.lower()
    brand = BRANDS.get(author, author) or next((v for k, v in ALIASES.items() if lower.startswith(k)), '')
    if not brand:
        raise ValueError(f'Check brand for {name}')
    icon = ICONS.get(brand, brand.lower())
    if lower.startswith('palm'):
        icon = 'palm'
    if lower.startswith('gemma'):
        icon = 'gemma'
    if not re.fullmatch('[a-z0-9]+', icon) or not (DATA.parent/'public/logos'/f'{icon}.svg').exists():
        icon = None
    series = {'OpenAI': 'GPT', 'Anthropic': 'Claude', 'Google': 'Gemini', 'Meta': 'Llama',
              'Z.ai': 'GLM', 'Microsoft': 'Phi', 'Mistral AI': 'Mistral',
              'xAI': 'Grok', 'Thinking Machines': 'Inkling'}.get(brand, brand)
    for word in ('Opus', 'Sonnet', 'Haiku', 'Fable'):
        if word in name and brand == 'Anthropic':
            series = 'Claude ' + word
    for prefix, family in [('gpt-oss', 'gpt-oss'), ('o1', 'OpenAI o'), ('o3', 'OpenAI o'),
                           ('o4', 'OpenAI o'), ('palm', 'PaLM'), ('gemma', 'Gemma'),
                           ('muse', 'Muse'), ('mixtral', 'Mixtral'), ('qwq', 'QwQ'),
                           ('deepseek-r', 'DeepSeek R'), ('deepseek-v', 'DeepSeek V')]:
        if lower.replace(' ', '-').startswith(prefix):
            series = family
    if 'coder' in lower and brand in ('DeepSeek', 'Qwen'):
        series = brand + ' Coder'
    return dict(brand=brand, series=series, icon=icon)


def validate(payload, previous=None):
    if payload['source'] != SOURCE or not re.fullmatch('[0-9a-f]{64}', payload['sha256']):
        raise ValueError('Invalid Epoch provenance')
    if {k: tuple(v) for k, v in payload['tests'].items()} != TESTS:
        raise ValueError('Unexpected benchmark version or file')
    rows = payload['models']
    ids, names, runs = set(), set(), set()
    day = date.fromisoformat(payload['asOf'])
    if day > datetime.now(timezone.utc).date():
        raise ValueError('Future Epoch snapshot')
    for row in rows:
        key, name = row['id'], row['name']
        if (key in ids or name in names or not name or not re.fullmatch(r'[\w.-]+/[\w.-]+', key)
                or '..' in key or '--' in key):
            raise ValueError(f'Invalid or duplicate model {key}')
        if (not row['brand'] or not row['series'] or
                (row['open'] is not None and type(row['open']) is not bool)):
            raise ValueError(f'Invalid brand, series or weight label: {key}')
        ids.add(key)
        names.add(name)
        if date.fromisoformat(row['date']) > date.fromisoformat(payload['asOf']):
            raise ValueError(f'Future date for {name}')
        score = row['eci']
        ci = row['ci']
        if not math.isfinite(score) or (ci is not None and (
                len(ci) != 2 or not all(map(math.isfinite, ci)) or not ci[0] <= score <= ci[1])):
            raise ValueError(f'Invalid ECI for {name}')
        for metric, run in row['runs'].items():
            run_key = (metric, run['id'])
            if run_key in runs or (run['started'] and datetime.fromisoformat(run['started']).date() > day):
                raise ValueError(f'Duplicate or future run {metric} for {name}')
            runs.add(run_key)
            if metric not in TESTS or not run['version'] or not run['id'] or not 0 <= run['mean'] <= 1:
                raise ValueError(f'Check run {metric} for {name}')
    if previous:
        if day < date.fromisoformat(previous['asOf']):
            raise ValueError('Snapshot date moved backwards')
        for k in ['eci', *TESTS]:
            def count(dataset):
                return sum(k == 'eci' or k in x['runs'] for x in dataset['models'])
            if count(payload) < count(previous) * .9:
                raise ValueError(f'Coverage drop: {k}')


def track_snapshot(payload, previous=None, path=FILE.with_name('epoch-history.jsonl')):
    # Append once per upstream revision. Git retains the observations themselves.
    history = path.read_text().splitlines() if path.exists() else []
    last = json.loads(history[-1]) if history else None
    if last and last['sha256'] == payload['sha256']:
        return
    if last and (not previous or last['sha256'] != previous['sha256']):
        raise ValueError('History does not match previous Epoch export')
    now = {m['id']: m for m in payload['models']}
    old = {m['id']: m for m in previous['models']} if previous else {}
    common = now.keys() & old.keys()
    counts = {k: sum(k in m['runs'] for m in now.values()) for k in TESTS}
    change = dict(added=len(now.keys() - old.keys()), removed=len(old.keys() - now.keys()),
                  revisedECI=sum(now[i]['eci'] != old[i]['eci'] for i in common),
                  revisedRuns=sum(now[i]['runs'] != old[i]['runs'] for i in common))
    row = dict(asOf=payload['asOf'], sha256=payload['sha256'], models=len(now),
               brands=len({m['brand'] for m in now.values()}), coverage=counts,
               changes=change if previous else None)
    with path.open('a') as output:
        print(json.dumps(row, separators=(',', ':')), file=output)


def extract(blob, day):
    archive = zipfile.ZipFile(io.BytesIO(blob))
    def rows(file):
        return csv.DictReader(io.StringIO(archive.read(file + '.csv').decode('utf-8-sig')))
    links = json.loads((DATA / 'epoch-links.json').read_text())
    result = {}
    for r in rows('epoch_capabilities_index/eci_scores'):
        name = r['Model']
        if name in result:
            raise ValueError(f'Duplicate {name}')
        slug = re.sub('[^a-z0-9.]+', '-', name.lower()).strip('-')
        ci = [r['eci_ci_low'], r['eci_ci_high']]
        result[name] = dict(id=links.get(name, 'epoch/' + slug), name=name,
            org=r['Organization'], date=r['date'], eci=float(r['eci']),
            ci=list(map(float, ci)) if any(ci) else None,
            open={'Open weights': True, 'Closed weights': False}.get(r['Accessibility group']),
            **identity(name, r['Organization']), runs={})
    if links.keys() - result.keys():
        raise ValueError(f'Review renamed or removed models: {links.keys() - result.keys()}')
    # The processed performance field can be transformed. Use this table ONLY
    # to identify the version, then retrieve mean_score from the named raw run.
    pairs = list(rows('epoch_capabilities_index/processed_data_for_eci'))
    for key, (benchmark, file) in TESTS.items():
        raw = {}
        for r in rows(file):
            raw.setdefault(r['Model version'], []).append(r)
        for p in pairs:
            if p['benchmark'] != benchmark:
                continue
            item, version = result[p['Model']], p['model_version']
            run, = raw[version]  # reject ambiguous matches
            if key in item['runs']:
                raise ValueError(f'Duplicate {key} for {item["name"]}')
            item['runs'][key] = dict(version=version, mean=float(run['mean_score']),
                                     started=run['Started at'] or None, id=run['id'])
    return dict(asOf=day, source=SOURCE, sha256=hashlib.sha256(blob).hexdigest(),
                credit='Epoch AI · Epoch Capabilities Index & Capabilities and benchmarking · CC BY 4.0',
                license='https://creativecommons.org/licenses/by/4.0/',
                tests=TESTS, models=sorted(result.values(), key=lambda x: x['id']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    if args.archive:
        blob = args.archive.read_bytes()
    else:
        with urlopen(SOURCE, timeout=90) as response:
            blob = response.read()
    data = extract(blob, datetime.now(timezone.utc).date().isoformat())
    previous = json.loads(FILE.read_text()) if FILE.exists() else None
    validate(data, previous)
    if len(data['models']) < 200 or any(not any(k in m['runs'] for m in data['models']) for k in TESTS):
        raise ValueError('Incomplete Epoch snapshot')
    track_snapshot(data, previous)
    FILE.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n')
    print(data['asOf'], len(data['models']), 'models,', sum(len(r['runs']) for r in data['models']), 'runs')
