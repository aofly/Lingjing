"""Independent acquisition. No network calls during Nuxt builds."""

import gzip
import hashlib
import json
import math
import os
from collections import Counter, defaultdict
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

import epoch
import arena as leaderboard

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BOARDS = ("eci", "aa", "arena")
KEYS = ("models", *BOARDS, "usage")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def write(path, value):
    raw = value if isinstance(value, bytes) else encode(value) + b"\n"
    if path.exists() and path.read_bytes() == raw:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)


def read(path):
    return json.loads(path.read_bytes()) if path.exists() else {}


def api(url, headers):
    with urlopen(Request(url, headers=headers), timeout=75) as response:
        return json.load(response)


class Unavailable(Exception):
    pass


def aa():
    if not os.getenv("AA_API_KEY") or os.getenv("AA_PUBLIC_REDISTRIBUTION") != "approved":
        raise Unavailable("需公开再分发授权及 AA API 密钥")
    rows = []
    for page in range(1, 101):
        res = api(
            f"https://artificialanalysis.ai/api/v2/language/models/free?page={page}",
            {"x-api-key": os.environ["AA_API_KEY"]},
        )
        if res["pagination"]["page"] != page:
            raise ValueError("AA tier/page")
        if page == 1:
            version = str(res["intelligence_index_version"])
        if version != str(res["intelligence_index_version"]):
            raise ValueError("Changed AA version")
        for r in res["data"]:
            scores = {k: v for k, v in r["evaluations"].items() if type(v) in (int, float)}
            rows.append(
                dict(
                    name=r["name"],
                    uid=r["id"],
                    org=(r.get("model_creator") or {}).get("name", ""),
                    date=r.get("release_date") or "",
                    scores=scores,
                    runs={},
                    slug=r["slug"],
                    pricing=r["pricing"],
                    performance=r["performance_v3"],
                )
            )
        if not res["pagination"]["has_more"]:
            if not any("artificial_analysis_intelligence_index" in r["scores"] for r in rows):
                raise ValueError("Missing Intelligence Index")
            return rows, None, version
    raise ValueError("AA pagination limit")


def usage(previous):
    token = os.getenv("OPENROUTER_API_KEY")
    if not token:
        if previous:
            raise Unavailable("保留已有快照，日榜同步需 OpenRouter API 密钥")
        public = read(DATA / "openrouter-public.json")
        rows = []
        for period in ("day", "week", "month"):
            for i, (name, org, n, change) in enumerate(public[period]):
                scale = {"T": 10**12, "B": 10**9}[n[-1]]
                rows.append(
                    dict(
                        date=public["asOf"],
                        period=period,
                        name=name,
                        org=org,
                        tokens=round(float(n[:-1]) * scale),
                        change=change,
                        rank=i + 1,
                    )
                )
        return rows, None, "Top 10"
    start = date(2025, 1, 1)
    end = datetime.now(timezone.utc).date() - timedelta(days=1)
    rows = []
    # Only backfill once. Revalidate a rolling window for upstream corrections.
    if previous.get("version") == "v1" and previous.get("span"):
        start = max(start, date.fromisoformat(previous["span"][1]) - timedelta(days=30))
        rows = [r for r in previous["rows"] if r["date"] < str(start)]
        if start > end:
            raise ValueError("Future ranking snapshot")
    while start <= end:
        through = min(end, start + timedelta(days=364))
        url = f"https://openrouter.ai/api/v1/datasets/rankings-daily?start_date={start}&end_date={through}"
        res = api(url, {"Authorization": "Bearer " + token})
        meta = res["meta"]
        if (meta["version"], meta["start_date"], meta["end_date"]) != ("v1", str(start), str(through)):
            raise ValueError("Unexpected daily coverage")
        days = defaultdict(list)
        for r in res["data"]:
            days[r["date"]].append((r["model_permaslug"], int(r["total_tokens"])))
        while start <= through:
            group = days[str(start)]
            named = sorted((r for r in group if r[0] != "other"), key=lambda r: -r[1])
            other = [r for r in group if r[0] == "other"]
            if not 1 <= len(named) <= 50 or len(other) != 1:
                raise ValueError("Incomplete daily ranking")
            for i, (name, tokens) in enumerate(named + other):
                rows.append(
                    dict(
                        date=str(start),
                        period="daily",
                        name=name,
                        org=name.partition("/")[0],
                        tokens=tokens,
                        rank=i + 1 if name != "other" else None,
                        change="",
                    )
                )
            start += timedelta(days=1)
    return rows, meta["as_of"], "v1"


def validate(key, rows, old=()):
    if not rows or len(rows) < 0.9 * len(old):
        raise ValueError("Coverage drop")
    days, ids = [], set()
    for row in rows:
        if key == "models":
            day = row.get("Publication date")
            identity = (row["Model"], row.get("Organization"), day, row.get("Link"))
            datetime.fromisoformat(row["Last modified"])
        else:
            day = row["boardDate"] if key == "arena" else row["date"]
            identity = (row.get("uid", row["name"]),)
            if not row["name"] or not isinstance(row["org"], str):
                raise ValueError("Missing identity")
            if key == "usage":
                identity += (day, row["period"])
                if type(row["tokens"]) != int or row["tokens"] < 0:
                    raise ValueError("Invalid token quantity")
            elif any(type(v) not in (int, float) or not math.isfinite(v) for v in row["scores"].values()):
                raise ValueError("Invalid scores")
        if identity in ids:
            raise ValueError("Duplicate identity")
        ids.add(identity)
        if day:
            date.fromisoformat(day)
            days.append(day)
    if key in BOARDS:

        def coverage(records):
            return Counter(k for r in records for k in r["scores"])

        new = coverage(rows)
        if not new or any(n >= 10 and new[k] < n * 0.9 for k, n in coverage(old).items()):
            raise ValueError("Metric coverage drop")
    if key == "models":
        for field in [
            "Parameters",
            "Training compute (FLOP)",
            "Training dataset size (total)",
            "Training compute cost (2023 USD)",
            "Training time (hours)",
            "Active parameters",
        ]:
            numbers = [float(n) for r in rows if field in r for n in r[field].split(",")]
            if not all(math.isfinite(n) and n >= 0 for n in numbers):
                raise ValueError("Invalid technology value")
            if len(numbers) < 0.9 * sum(field in r for r in old):
                raise ValueError("Lost technical coverage")
    if key == "models" and (len(rows) < 3000 or len(days) < 0.95 * len(rows)):
        raise ValueError("Missing catalog")
    if key == "eci" and (len(rows) < 200 or not set(epoch.TESTS).issubset(new) or new["ECI"] != len(rows)):
        raise ValueError("Missing ECI")
    return [min(days), max(days)] if days else []


def acquire(key, old):
    if key in ("models", "eci"):
        return *epoch.fetch(key), ""
    if key == "usage":
        return usage(old)
    if key == "aa":
        return aa()
    info = leaderboard.metadata()
    if old and read(DATA / "checks.json")["arena"].get("sha") == info["sha"]:
        return old["rows"], old["upstream"], info["sha"]
    groups = leaderboard.latest(info)
    return (
        [dict(r, uid=k + ":" + r["uid"]) for k in sorted(groups) for r in groups[k]],
        info["lastModified"],
        info["sha"],
    )


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dataset_path(folder, key):
    return folder / ("arena.json.gz" if key == "arena" else f"{key}.json")


def dataset(folder, key):
    path = dataset_path(folder, key)
    if key == "arena" and path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    return read(path)


def sync(key, folder):
    path = dataset_path(folder, key)
    old = dataset(folder, key)
    check = dict(checked=now(), revision=old.get("revision"))
    try:
        rows, upstream, version = acquire(key, old)
        if key == "arena":
            sha = version
            version = "Arena · 官方榜单"

        span = validate(key, rows, old.get("rows", []))
        if old and old["span"] and (not span or span[-1] < old["span"][-1]):
            raise ValueError("Date regression")
        if upstream:
            datetime.fromisoformat(upstream)
            if old.get("upstream") and upstream < old["upstream"]:
                raise ValueError("Upstream regression")
        revision = hashlib.sha256(encode([version, rows])).hexdigest()
        stamp = now()
        changed = check["revision"] != revision
        if changed:
            if old and key in ("eci", "aa"):
                archive = folder / "history" / key / (old["revision"] + ".json.gz")
                write(archive, gzip.compress(encode(old), mtime=0))
            snapshot = dict(
                revision=revision, synced=stamp, upstream=upstream, version=version, span=span, rows=rows
            )
            write(path, gzip.compress(encode(snapshot), mtime=0) if key == "arena" else snapshot)
        if key == "arena":
            check["sha"] = sha
        check.update(
            status="changed" if changed else "same", revision=revision, synced=stamp, upstream=upstream
        )
    except Unavailable as e:
        check.update(status="blocked", message=str(e))
    except Exception as e:
        # Never store request bodies, secrets or signed URLs in repository logs.
        check.update(status="failed", message="校验或下载失败 · " + type(e).__name__)
        print(key, type(e).__name__, getattr(e, "code", ""))
    return check


def refresh(folder=DATA):
    checks = read(folder / "checks.json")
    for key in KEYS:
        last = checks.get(key, {})
        current = sync(key, folder)
        for field in ("synced", "upstream"):
            if field not in current and field in last:
                current[field] = last[field]
        checks[key] = current
        print(key, current["status"], current.get("message", ""))
    write(folder / "checks.json", checks)
