"""Sanity checks for Nuxt's actual static output, without a dev server."""
import json
import re
import sqlite3
import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from catalog import SNAPSHOT, METRICS, fingerprint

output = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / '.output/public'
catalog = json.loads((output / 'models.json').read_text())
models = catalog['models']
with sqlite3.connect(f'file:{output}/catalog.sqlite?mode=ro', uri=True) as conn:
    assert conn.execute('SELECT count(*) FROM models').fetchone()[0] == len(models)
    assert conn.execute('SELECT platform_date FROM metadata').fetchone()[0] == catalog['platform']['date']
sitemap = ElementTree.parse(output / 'sitemap.xml')
urls = {e.text for e in sitemap.iterfind('.//{*}loc')}
for m in models:
    path = 'model/' + m['id'].replace('/', '--')
    html = unescape((output / path / 'index.html').read_text())
    assert m['name'] in html and 'application/ld+json' in html, path
    assert 'https://ai.xingaofei.com/' + path in urls, path
assert len(urls) == len(models) + 6
for path in ['', 'models', 'rankings', 'compare', 'timeline', 'about']:
    assert (output / path / 'index.html').is_file(), path
assert (output / '404.html').is_file()
assert 'Sitemap: https://ai.xingaofei.com/sitemap.xml' in (output / 'robots.txt').read_text()
# Check direct visits, Nuxt client navigation and same-origin assets on a case-sensitive filesystem.
targets = set()
for url in urls:
    route = urlsplit(url).path.lstrip('/')
    directory = output / route
    html = (directory / 'index.html').read_text()
    assert f'rel="canonical" href="{url}"' in html, route
    json.loads((directory / '_payload.json').read_text())
    targets.update(re.findall(r' (?:href|src)="(/(?!/)[^"]*)"', html))
for css in (output / '_nuxt').rglob('*.css'):
    targets.update(re.findall(r"""url\(["']?(/(?!/)[^"')]+)""", css.read_text()))
for target in targets:
    file = output / unquote(urlsplit(unescape(target)).path).lstrip('/')
    assert file.is_file() or (file / 'index.html').is_file(), target
print(f'Passed: {len(models)} details, {len(urls)} URLs, JSON & SQLite')
home = (output/'index.html').read_text()
history = (output/'timeline/index.html').read_text()
assert 'Token' not in home and '输入 / 1M' not in home
assert '全球模型全景' in home and '系列演进' in home
for m in models:
    if not m['official']:
        assert m['released'] is None
        continue
    html = unescape((output/'model'/m['id'].replace('/', '--')/'index.html').read_text())
    assert m['official'] in html, m['id']
    if m['released']:
        assert m['released'] in html and m['name'] in unescape(history), m['id']

epoch = json.loads((output / 'epoch.json').read_text())
with sqlite3.connect(f'file:{output}/catalog.sqlite?mode=ro', uri=True) as conn:
    assert not conn.execute('PRAGMA foreign_key_check').fetchall()
    assert conn.execute('SELECT count(*) FROM epoch').fetchone()[0] == len(epoch['models'])
    assert json.loads(conn.execute('SELECT record FROM epoch_metadata').fetchone()[0])['sha256'] == epoch['sha256']
for e in epoch['models']:
    page = unescape((output / 'model' / e['id'].replace('/', '--') / 'index.html').read_text())
    assert 'Epoch 能力评测' in page and e['name'] in page and e['date'] in page, e['id']
    for run in e['runs'].values():
        assert run['version'] in page and run['id'] in page
    if e['icon']:
        assert (output / 'logos' / (e['icon'] + '.svg')).exists()
print(f"Passed: {len(epoch['models'])} Epoch profiles and their benchmark provenance")

revision = json.loads((output / 'epoch-history.jsonl').read_text().splitlines()[-1])
assert revision['sha256'] == epoch['sha256']
assert revision['models'] == len(epoch['models'])
assert revision['coverage'] == {
    key: sum(key in m['runs'] for m in epoch['models']) for key in epoch['tests']
}


platform_history = (output / 'platform-history.jsonl').read_text().splitlines()
latest = json.loads(platform_history[-1])
meta, *observations = map(json.loads, SNAPSHOT.read_text().splitlines())
assert latest['sha256'] == fingerprint(observations)
assert latest['coverage'] == {k: sum(m[k] is not None for m in observations) for k in METRICS}
assert latest['asOf'] <= meta['date']
by_id = {m['id']: m for m in models}
for e in epoch['models']:
    m = by_id[e['id']]
    assert m['brand'] == e['brand'] and m['series'] == e['series'], e['id']
    assert m['weightConflict'] == (None not in (m['open'], e['open']) and m['open'] != e['open'])
print('Passed: navigation groups, weight provenance and platform history')
