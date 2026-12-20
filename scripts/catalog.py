"""Build a small search index, profile shards and independent observations."""
import gzip
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict

from sync import BOARDS, DATA, KEYS, ROOT, encode, read, refresh, validate, write

OUT = ROOT/'generated'
WEB = OUT/'public'
ORG = {'meta ai': 'Meta', 'meta': 'Meta', 'z.ai (zhipu ai)': 'Z.ai',
       'z-ai': 'Z.ai', 'x-ai': 'xAI', 'moonshotai': 'Moonshot',
       'openai': 'OpenAI', 'anthropic': 'Anthropic', 'tencent': 'Tencent',
       'deepseek': 'DeepSeek', 'minimax': 'MiniMax', 'nvidia': 'Nvidia',
       'mistralai': 'Mistral AI', 'google deepmind': 'Google',
       'microsoft research': 'Microsoft', 'google': 'Google'}


def brand(org):
    first = org.partition(',')[0].strip()
    return ORG.get(first.lower(), first)


def canonical(name):
    # Keep decimal points, sizes, qualifiers, dates, and reasoning modes.
    return re.sub(r'[-_\s]+', '', unicodedata.normalize('NFKC', name).casefold())


def identity(r, duplicate):
    key = [r['Model'], r.get('Organization', '')]
    if duplicate:
        key += [r.get('Publication date'), r.get('Link')]
    return hashlib.sha256(encode(key)).hexdigest()[:12]


def index(rows):
    counts = Counter((r['Model'], r.get('Organization')) for r in rows)
    models, shards = [], defaultdict(dict)
    for r in rows:
        uid = identity(r, counts[r['Model'], r.get('Organization')] > 1)
        if uid in shards[uid[:2]]:
            raise ValueError('Catalog ID collision')
        shards[uid[:2]][uid] = r
        models.append(dict(id=uid, name=r['Model'], org=r.get('Organization', ''),
                           brand=brand(r.get('Organization', '')), date=r.get('Publication date', ''),
                           domain=r.get('Domain', ''), country=r.get('Country (of organization)', ''),
                           weight=r.get('Open model weights?', ''), frontier=bool(r.get('Frontier model') == 'True')))
    return sorted(models, key=lambda m: m['date'], reverse=True), shards


def matcher(models):
    lookup = defaultdict(list)
    for m in models:
        lookup[canonical(m['name'])].append(m)

    def match(r):
        name, org = r['name'], brand(r['org'])
        day = ''
        if r.get('period') == 'daily':
            parts = re.fullmatch(r'[^/]+/(.+)-(\d{4})(\d\d)(\d\d)', name)
            if not parts:
                return None
            name, year, month, num = parts.groups()
            day = '-'.join([year, month, num])
        found = lookup[canonical(name)]
        if not org or len(found) != 1 or org != found[0]['brand']:
            return None
        if day and day != found[0]['date']:
            return None
        return found[0]['id']
    return match


def project(key, snapshot, match):
    items = []
    for record in snapshot['rows']:
        item = {k: v for k, v in record.items() if k != 'inputs'}
        item.update(brand=brand(record['org']), model=match(record))
        items.append(item)
    if key in BOARDS:
        items.sort(key=lambda r: r['name'])
    return items


def build():
    catalog = read(DATA/'models.json')
    models, shards = index(catalog['rows'])
    match = matcher(models)
    write(OUT/'routes.json', [m['id'] for m in models])
    # Intern repeating country, institution and domain strings on the wire.
    keys = ('id','name','org','brand','date','domain','country','weight','frontier')
    pool = {}
    def intern(v):
        return pool.setdefault(v, len(pool))
    packed = [[m[k] if k in ('id','name','date','frontier') else intern(m[k])
               for k in keys] for m in models]
    write(OUT/'index.json', dict(pool=list(pool), rows=packed))
    write(WEB/'models.json', dict(source='Epoch AI, Data on AI models, https://epoch.ai/data/ai-models',
                                 license='CC BY 4.0', **catalog))
    for part, records in shards.items():
        write(WEB/'profiles'/f'{part}.json', records)
    fields = ['Parameters', 'Training compute (FLOP)', 'Training dataset size (total)',
              'Training compute cost (2023 USD)', 'Training time (hours)', 'Active parameters']
    write(WEB/'technology.json', {uid: [float(r[k]) if k in r and ',' not in r[k] else None for k in fields]
                                  for records in shards.values() for uid, r in records.items()})
    manifest = {}
    checks = read(DATA/'checks.json')
    for key in KEYS:
        info = manifest[key] = dict(checks[key], count=0, span=[], history=[], linked=0)
        dataset = read(DATA/f'{key}.json')
        if not dataset:
            if info.get('revision'):
                raise ValueError('Missing dataset')
            continue
        rows = dataset['rows']
        digest = hashlib.sha256(encode([dataset['version'], rows])).hexdigest()
        if digest != info['revision'] or validate(key, rows) != dataset['span']:
            raise ValueError('Invalid revision ' + key)
        info.update(count=len(rows), span=dataset['span'], version=dataset['version'],
                    captured=dataset['synced'])
        if key == 'models':
            continue
        items = project(key, dataset, match)
        info['linked'] = sum(bool(r['model']) for r in items)
        if key == 'eci':
            starts = [run['started'] for r in rows for run in r['runs'].values() if run['started']]
            info.update(runs=sum(len(r['runs']) for r in rows), runSpan=[min(starts), max(starts)])
            write(WEB/'eci-inputs.json', {r['name']: r['inputs'] for r in rows})
        write(WEB/f'{key}.json', items)
        if key in BOARDS:
            for path in (DATA/'history'/key).glob('*.gz'):
                archive = json.loads(gzip.decompress(path.read_bytes()))
                info['history'].append({k: archive[k] for k in ('synced','revision','version','span','upstream')})
                write(WEB/'history'/key/(archive['revision']+'.json'), project(key, archive, match))
            info['history'].sort(key=lambda x: x['synced'], reverse=True)
        print(key, len(items), 'linked:', info['linked'], info.get('runs'), info.get('runSpan'))
    write(OUT/'manifest.json', manifest)


if __name__ == '__main__':
    if sys.argv[1:] == ['refresh']:
        refresh()
    build()
