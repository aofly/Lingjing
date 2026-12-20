"""Build a small search index, profile shards and independent observations."""

import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict

from sync import BOARDS, DATA, KEYS, ROOT, encode, read, refresh, validate, write

import arena
import feeds
import research
from identities import brand, canonical, enrich, FLAGS
from sync import dataset as snapshot


OUT = ROOT / "generated"
WEB = OUT / "public"


def identity(r, duplicate):
    key = [r["Model"], r.get("Organization", "")]
    if duplicate:
        key += [r.get("Publication date"), r.get("Link")]
    return hashlib.sha256(encode(key)).hexdigest()[:12]


def index(rows):
    counts = Counter((r["Model"], r.get("Organization")) for r in rows)
    models, shards = [], defaultdict(dict)
    for r in rows:
        uid = identity(r, counts[r["Model"], r.get("Organization")] > 1)
        if uid in shards[uid[:2]]:
            raise ValueError("Catalog ID collision")
        shards[uid[:2]][uid] = r
        models.append(
            dict(
                id=uid,
                name=r["Model"],
                org=r.get("Organization", ""),
                brand=brand(r.get("Organization", "")),
                date=r.get("Publication date", ""),
                domain=r.get("Domain", ""),
                country=r.get("Country (of organization)", ""),
                weight=r.get("Open model weights?", ""),
                frontier=bool(r.get("Frontier model") == "True"),
            )
        )
    return sorted(models, key=lambda m: m["date"], reverse=True), shards


def matcher(models):
    lookup = defaultdict(list)
    for m in models:
        lookup[canonical(m["name"])].append(m)

    def match(r):
        name, org = r["name"], brand(r["org"])
        day = ""
        if r.get("period") == "daily":
            parts = re.fullmatch(r"[^/]+/(.+)-(\d{4})(\d\d)(\d\d)", name)
            if not parts:
                return None
            name, year, month, num = parts.groups()
            day = "-".join([year, month, num])
        found = lookup[canonical(name)]
        if not org or len(found) != 1 or org != found[0]["brand"]:
            return None
        if day and day != found[0]["date"]:
            return None
        return found[0]["id"]

    return match


def project(key, snapshot, match):
    items = []
    for record in snapshot["rows"]:
        item = {k: v for k, v in record.items() if k != "inputs"}
        item.update(
            brand=brand(record["org"]),
            model=record.get("model") if key == "arena" else record.get("model") or match(record),
        )
        items.append(item)
    if key in BOARDS:
        items.sort(key=lambda r: r["name"])
    return items


def research_assets(checks):
    registry = {}
    atlas = {}
    summary = {}
    companies = {}
    for key in research.FILES:
        metrics = feeds.verified(key, checks)
        if research.validate(metrics, checks[key]) != checks[key]["count"]:
            raise ValueError("Series count " + key)
        registry[key] = dict(page=research.PAGES[key], captured=checks[key]["captured"], metrics=[])
        for metric in metrics:
            points = sorted(metric.pop("points"), key=lambda p: p[1])
            code = metric["id"]
            for name, day, value, attrs in points:
                if "org" in attrs:
                    attrs["brand"] = brand(attrs["org"])
            if key == "companies":
                for _, _, _, attrs in points:
                    if attrs.get("brand"):
                        companies.setdefault(attrs["brand"], code)
            if code == "revenue":
                name, day, v, _ = points[-1]
                summary["industry"] = dict(
                    name=name + " 年化营收估计", day=day, value=f"{v / 1e8:,.1f} 亿美元"
                )
            elif code == "centers":
                write(
                    OUT / "construction.json",
                    [
                        dict(name=name, day=day, capacity=round(v))
                        for name, day, v, _ in reversed(points[-2:])
                    ],
                )
                summary["compute"] = dict(
                    name="有建设节点的数据中心",
                    day="截至 " + points[-1][1],
                    value=str(len({p[0] for p in points})) + " 座",
                )
            elif code == "chips":
                name, day, v, _ = max(points, key=lambda p: p[2])
                summary["hardware"] = dict(name=name + " · 张量峰值", day=day, value=f"{v:,.0f} TFLOP/s")
            elif code == "papers":
                name, day, v, _ = next(p for p in reversed(points) if p[0] == "数学")
                summary["impact"] = dict(name="arXiv 数学论文披露 AI 使用", day=day, value=f"{v:.1f}%")
            write(WEB / "research" / f"{code}.json", points)
            registry[key]["metrics"].append(
                dict(metric, count=len(points), start=points[0][1], end=points[-1][1])
            )
            if code in ("centers", "clusters", "trade"):
                latest = {}
                for name, day, value, attrs in points:
                    if attrs.get("country"):
                        latest[name] = [attrs["country"], name, day, value]
                        if "lat" in attrs and "lon" in attrs:
                            latest[name].extend([attrs["lon"], attrs["lat"]])
                atlas[code] = list(latest.values())
    write(OUT / "companies.json", companies)
    write(OUT / "summary.json", summary)
    write(WEB / "atlas.json", atlas)
    write(OUT / "research.json", registry)
    history = feeds.verified("arenaHistory", checks)
    periods = defaultdict(list)
    for config, days in history.items():
        for day, rows in sorted(days.items()):
            # Method boundaries, including changes to the reference scale.
            era = sum(day >= boundary for boundary in ("2024-01-09", "2025-05-16", "2025-07-23"))
            periods[config + str(era)].append([day, sorted(rows, key=lambda r: r[3])])
    timeline = []
    for key, entries in periods.items():
        timeline.append(dict(key=key, start=entries[0][0], end=entries[-1][0], count=len(entries)))
        write(WEB / "arena-history" / f"{key}.json", entries)
        write(
            WEB / "arena-history" / f"{key}-podium.json",
            [[day, rows[:3], len(rows)] for day, rows in entries],
        )
    write(OUT / "periods.json", timeline)


def build():
    catalog = read(DATA / "models.json")
    models, shards = index(catalog["rows"])
    checks = read(DATA / "checks.json")
    research_assets(checks)
    raw = {k: snapshot(DATA, k) for k in KEYS}
    # Validate original records before adding site IDs or backfilled publication dates.
    for k, data in raw.items():
        if data and (
            feeds.digest([data["version"], data["rows"]]) != checks[k]["revision"]
            or validate(k, data["rows"]) != data["span"]
        ):
            raise ValueError("Invalid revision " + k)
    prices = feeds.verified("prices", checks)
    enrich(
        models,
        shards,
        dict(
            eci=raw["eci"]["rows"],
            prices=prices,
            aa=raw["aa"].get("rows", []),
            arena=raw["arena"]["rows"],
            usage=raw["usage"]["rows"],
        ),
    )
    match = matcher(models)
    write(OUT / "flags.json", FLAGS)
    write(WEB / "prices.json", prices)
    write(
        OUT / "recent.json",
        [
            dict(name=p["name"], day=p["listed"], id=p["model"])
            for p in sorted(prices, key=lambda p: p["listed"], reverse=True)
            if p.get("model")
        ][:4],
    )
    print("Catalog", len(models), "prices", sum("model" in r for r in prices), "of", len(prices))
    write(OUT / "routes.json", [m["id"] for m in models])
    # Intern repeating country, institution and domain strings on the wire.
    keys = ("id", "name", "org", "brand", "date", "domain", "country", "weight", "frontier", "aliases")
    pool = {}

    def intern(v):
        return pool.setdefault(v, len(pool))

    packed = [
        [m[k] if k in ("id", "name", "date", "frontier") else intern(m[k]) for k in keys] for m in models
    ]
    write(OUT / "index.json", dict(pool=list(pool), rows=packed))
    write(
        WEB / "models.json",
        dict(
            source="Epoch AI, Data on AI models, https://epoch.ai/data/ai-models",
            license="CC BY 4.0",
            **catalog,
        ),
    )
    for part, records in shards.items():
        write(WEB / "profiles" / f"{part}.json", records)
    fields = [
        "Parameters",
        "Training compute (FLOP)",
        "Training dataset size (total)",
        "Training compute cost (2023 USD)",
        "Training time (hours)",
        "Active parameters",
    ]
    write(
        WEB / "technology.json",
        {
            uid: [float(r[k]) if k in r and "," not in r[k] else None for k in fields]
            for records in shards.values()
            for uid, r in records.items()
        },
    )
    manifest = {"prices": checks["prices"]}
    for key in KEYS:
        info = manifest[key] = dict(checks[key], count=0, span=[], history=[], linked=0)
        dataset = raw[key]
        if not dataset:
            if info.get("revision"):
                raise ValueError("Missing dataset")
            continue
        rows = dataset["rows"]
        info.update(
            count=len(rows), span=dataset["span"], version=dataset["version"], captured=dataset["synced"]
        )
        if key == "models":
            continue
        items = project(key, dataset, match)
        info["linked"] = sum(bool(r["model"]) for r in items)
        if key == "eci":
            starts = [run["started"] for r in rows for run in r["runs"].values() if run["started"]]
            info.update(runs=sum(len(r["runs"]) for r in rows), runSpan=[min(starts), max(starts)])
            write(WEB / "eci-inputs.json", {r["name"]: r["inputs"] for r in rows})
        if key == "arena":
            groups = defaultdict(list)
            for row in items:
                groups[next(iter(row["scores"]))].append(row)
            for metric, group in groups.items():
                group.sort(key=lambda r: r["ranks"][metric])
                if metric != arena.MAIN:
                    write(WEB / "arena" / (metric.replace("/", "--") + ".json"), group)
            info.update(
                metrics=sorted(groups),
                total=len(items),
                linked=sum(bool(r["model"]) for r in groups[arena.MAIN]),
            )
            items = groups[arena.MAIN]
            info.update(count=len(items), span=[items[0]["boardDate"]] * 2)
        write(WEB / f"{key}.json", items)
        if key in BOARDS:
            for path in (DATA / "history" / key).glob("*.gz"):
                archive = json.loads(gzip.decompress(path.read_bytes()))
                info["history"].append(
                    {k: archive[k] for k in ("synced", "revision", "version", "span", "upstream")}
                )
                write(WEB / "history" / key / (archive["revision"] + ".json"), project(key, archive, match))
            info["history"].sort(key=lambda x: x["synced"], reverse=True)
        print(key, len(items), "linked:", info["linked"], info.get("runs"), info.get("runSpan"))
    write(OUT / "manifest.json", manifest)


if __name__ == "__main__":
    if sys.argv[1:] == ["refresh"]:
        refresh()
        feeds.refresh_feeds()
    build()
