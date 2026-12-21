"""Epoch AI, Data on AI models and Capabilities & benchmarking, CC BY 4.0."""
import csv
import io
import re
import zipfile
from collections import defaultdict
from datetime import datetime
from html import unescape
from urllib.request import urlopen

# Use processed_data only for matching versions. Its transformed performance
# is not a raw score. Keep each task and tier independent.
TESTS = {
    'GPQA diamond': 'gpqa_diamond',
    'OTIS Mock AIME 2024-2025': 'otis_mock_aime_2024_2025',
    'SimpleQA Verified': 'simpleqa_verified',
    'FrontierMath-Tiers-1-3-v2-Private': 'frontiermath_tiers_1_3_v2',
    'FrontierMath-Tier-4-v2-Private': 'frontiermath_tier_4_v2',
    'FrontierMath-2025-02-28-Private': 'frontiermath',
    'FrontierMath-Tier-4-2025-07-01-Private': 'frontiermath_tier_4',
    'MirrorCode': 'mirrorcode',
    'Chess Puzzles': 'chess_puzzles',
    'MATH level 5': 'math_level_5',
    'Mystery Game Puzzles': 'mystery_game_puzzles',
    'Furniture Assembly': 'furniture_assembly',
    'EBR-bench': 'ebr_bench',
    'SpireClimb': 'spireclimb',
}


def updated(page, title):
    try:
        with urlopen('https://epoch.ai/' + page, timeout=25) as res:
            text = unescape(re.sub('<[^>]+>', '', res.read().decode()))
        match = re.search(title + r'\s*CSV,\s*Updated ([A-Za-z.]+ \d+, \d{4})', text)
        if match:
            month, rest = match[1].split(' ', 1)
            return datetime.strptime(month[:3] + ' ' + rest, '%b %d, %Y').date().isoformat()
    except (OSError, ValueError):
        pass
    return None


def fetch(key):
    models = key == 'models'
    path = 'ai_models' if models else 'benchmark_data'
    with urlopen(f'https://epoch.ai/data/{path}.zip', timeout=90) as res:
        archive = zipfile.ZipFile(io.BytesIO(res.read()))

    if b'creativecommons.org/licenses/by/4.0' not in archive.read('README.md'):
        raise ValueError('Review Epoch license')

    def rows(file):
        return csv.DictReader(io.StringIO(archive.read(file + '.csv').decode('utf-8-sig')))

    if models:
        records = [{k: v for k, v in r.items() if v} for r in rows('all_ai_models')]
        return records, updated('data/ai-models', 'All models')
    result = {}
    for r in rows('epoch_capabilities_index/eci_scores'):
        name = r['Model']
        if name in result:
            raise ValueError('Duplicate ECI model')
        ci = [r['eci_ci_low'], r['eci_ci_high']]
        result[name] = dict(name=name, org=r['Organization'], date=r['date'],
                            scores={'ECI': float(r['eci'])}, runs={}, inputs={},
                            ci=list(map(float, ci)) if any(ci) else None,
                            weight={'Open weights': 'Yes', 'Closed weights': 'No'}.get(r['Accessibility group'], ''))
    runs = defaultdict(list)
    for task, file in TESTS.items():
        for r in rows(file):
            runs[task, r['Model version']].append(r)
    for p in rows('epoch_capabilities_index/processed_data_for_eci'):
        task, version = p['benchmark'], p['model_version']
        row = result[p['Model']]
        if task in row['inputs']:
            raise ValueError('Duplicate benchmark pair')
        row['inputs'][task] = [version, p['performance'], p['source']]
        candidates = runs[task, version]
        if len(candidates) == 1:
            run = candidates[0]
            row['scores'][task] = float(run['mean_score'])
            row['runs'][task] = dict(version=version, started=run['Started at'], id=run['id'])
    return list(result.values()), updated('eci', 'ECI model scores')
