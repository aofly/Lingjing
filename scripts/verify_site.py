"""Sanity checks for Nuxt's actual static output, without a dev server."""

import json
import re

import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from catalog import OUT, WEB, read, KEYS, index

output = (
    Path(sys.argv[1]).resolve()
    if len(sys.argv) > 1
    else Path(__file__).resolve().parents[1] / ".output/public"
)
catalog = json.loads((output / "models.json").read_text())
models, _ = index(catalog["rows"])
assert len(catalog["rows"]) == len(models)
models = [
    dict(id=uid, name=r["Model"])
    for shard in (output / "profiles").glob("*.json")
    for uid, r in read(shard).items()
]
assert {m["id"] for m in models} == set(read(OUT / "routes.json"))
assert len(set(m["id"] for m in models)) == len(models)
manifest = read(OUT / "manifest.json")
for key in KEYS:
    if manifest[key]["count"] and key != "models":
        rows = read(output / (key + ".json"))
        assert len(rows) == manifest[key]["count"]
        assert {r["model"] for r in rows if r["model"]} <= {m["id"] for m in models}
for path in WEB.rglob("*.json"):
    assert (output / path.relative_to(WEB)).read_bytes() == path.read_bytes()
sitemap = ElementTree.parse(output / "sitemap.xml")
urls = {e.text for e in sitemap.iterfind(".//{*}loc")}
for m in models:
    path = "model/" + m["id"]
    html = unescape((output / path / "index.html").read_text())
    assert m["name"] in html and "application/ld+json" in html, path
    assert "https://ai.xingaofei.com/" + path in urls, path
assert len(urls) == len(models) + 11
for path in [
    "",
    "industry",
    "hardware",
    "compute",
    "impact",
    "models",
    "rankings",
    "compare",
    "timeline",
    "usage",
    "about",
]:
    assert (output / path / "index.html").is_file(), path
assert (output / "404.html").is_file()
assert "Sitemap: https://ai.xingaofei.com/sitemap.xml" in (output / "robots.txt").read_text()
# Check direct visits, Nuxt client navigation and same-origin assets on a case-sensitive filesystem.
targets = set()
for url in urls:
    route = urlsplit(url).path.lstrip("/")
    directory = output / route
    html = (directory / "index.html").read_text()
    assert f'rel="canonical" href="{url}"' in html, route
    json.loads((directory / "_payload.json").read_text())
    targets.update(re.findall(r' (?:href|src)="(/(?!/)[^"]*)"', html))
for css in (output / "_nuxt").rglob("*.css"):
    targets.update(re.findall(r"""url\(["']?(/(?!/)[^"')]+)""", css.read_text()))
for target in targets:
    file = output / unquote(urlsplit(unescape(target)).path).lstrip("/")
    assert file.is_file() or (file / "index.html").is_file(), target
home = (output / "index.html").read_text()
assert "全球模型能力全景" in home and "看见智能的" in home
if output.name == "static":
    assert read(output.parent / "config.json")["version"] == 3
print(f"Passed: {len(models)} profiles, {len(urls)} URLs, payloads and static assets")
