"""Sanity checks for Nuxt's actual static output, without a dev server."""
import json
import sqlite3
from html import unescape
from pathlib import Path
from xml.etree import ElementTree

output = Path(__file__).resolve().parents[1] / '.output/public'
catalog = json.loads((output / 'models.json').read_text())
models = catalog['models']
with sqlite3.connect(f'file:{output}/catalog.sqlite?mode=ro', uri=True) as conn:
    assert conn.execute('SELECT count(*) FROM models').fetchone()[0] == len(models)
    assert conn.execute('SELECT date FROM metadata').fetchone()[0] == catalog['date']
sitemap = ElementTree.parse(output / 'sitemap.xml')
urls = {e.text for e in sitemap.iterfind('.//{*}loc')}
for m in models:
    path = 'model/' + m['id'].replace('/', '--')
    html = unescape((output / path / 'index.html').read_text())
    assert m['name'] in html and 'application/ld+json' in html, path
    assert 'https://ai.xingaofei.com/' + path in urls, path
for path in ['', 'rankings', 'compare', 'timeline', 'about']:
    assert (output / path / 'index.html').is_file(), path
print(f'Passed: {len(models)} details, {len(urls)} URLs, JSON & SQLite')
