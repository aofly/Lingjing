"""Small, independently verifiable static partitions for supplementary sources."""

import gzip
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import arena
from sync import DATA, encode, now, read, write

PRICING = "https://openrouter.ai/api/v1/models"
BASE = "https://epoch.ai/data/"


def pricing(payload):
    rows = []
    for r in json.loads(payload)["data"]:
        route = r["id"]
        if route.startswith(("~", "openrouter/")) or ":" in route:
            continue  # dynamic aliases and service variants are not base models
        org, slug = route.split("/", 1)
        name = r["name"].split(": ", 1)[-1]

        def cost(k):
            v = r["pricing"].get(k)
            if v is not None and Decimal(v) >= 0:
                return float(Decimal(v) * 1_000_000)

        rows.append(
            dict(
                route=route,
                name=name,
                org=org,
                slug=slug,
                canonical=r["canonical_slug"],
                input=cost("prompt"),
                output=cost("completion"),
                listed=datetime.fromtimestamp(r["created"], timezone.utc).date().isoformat(),
                weight={True: "Yes", False: "No"}.get(r.get("is_open_weight"), ""),
                context=r.get("context_length"),
                inputs=r["architecture"]["input_modalities"],
                outputs=r["architecture"]["output_modalities"],
                card=r.get("hugging_face_id") or "",
            )
        )
    if len(rows) < 100 or len({r["route"] for r in rows}) != len(rows):
        raise ValueError("Invalid routes")
    if sum(r["input"] is not None and r["output"] is not None for r in rows) < 0.9 * len(rows):
        raise ValueError("Lost pricing coverage")
    return sorted(rows, key=lambda r: r["route"])


def packed(obj):
    return gzip.compress(encode(obj), compresslevel=6, mtime=0)


def unpack(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def download(url, previous):
    headers = {"If-None-Match": previous["etag"]} if previous.get("etag") else {}
    try:
        with urlopen(Request(url, headers=headers), timeout=100) as r:
            return r.read(), r.headers.get("ETag")
    except HTTPError as e:
        if e.code != 304 or not headers:
            raise
        return None, previous["etag"]


def update(key, fetch):
    path = DATA / "feeds" / f"{key}.json.gz"
    checks = read(DATA / "checks.json")
    previous = checks.get(key, {}) if path.exists() else {}
    status = dict(previous, checked=now())
    try:
        obj, meta = fetch(previous)
        changed = False
        if obj is not None:
            count = meta["count"]
            if not count or count < previous.get("count", 0) * 0.9:
                raise ValueError("Feed coverage drop")
            if meta.get("end", "") < previous.get("end", ""):
                raise ValueError("Date regression")
            revision = digest(obj)
            changed = previous.get("revision") != revision
            if changed:
                write(path, packed(obj))
                status.update(revision=revision, captured=now())
            status.update(meta)
        status.update(synced=now(), status="changed" if changed else "same")
    except Exception as e:
        status.update(status="failed")
        print(key, type(e).__name__, getattr(e, "code", ""))
    checks[key] = status
    write(DATA / "checks.json", checks)
    print(key, status["status"], status.get("count"))


def verified(key, checks):
    obj = unpack(DATA / "feeds" / f"{key}.json.gz")
    if digest(obj) != checks[key]["revision"]:
        raise ValueError("Feed revision mismatch: " + key)
    return obj


def router(previous):
    raw, tag = download(PRICING, previous)
    if raw is None:
        return None, {}
    rows = pricing(raw)
    return rows, dict(count=len(rows), etag=tag)


def historical(previous):
    info = arena.metadata()
    if info["sha"] == previous.get("sha"):
        return None, {}
    obj = arena.history(info)
    dates = [d for group in obj.values() for d in group]
    if previous:
        old = unpack(DATA / "feeds/arenaHistory.json.gz")
        for key, days in old.items():
            if days.keys() - obj[key].keys():
                raise ValueError("Missing historical dates")
    return obj, dict(
        count=sum(len(r) for group in obj.values() for r in group.values()),
        sha=info["sha"],
        start=min(dates),
        end=max(dates),
        upstream=info["lastModified"],
    )


def refresh_feeds():
    import research

    update("prices", router)
    update("arenaHistory", historical)
    for key, path in research.FILES.items():

        def fetch(previous):
            # Time-gated construction events can become eligible even without a new ETag.
            raw, tag = download(BASE + path, {} if key == "centers" else previous)
            if raw is None:
                return None, {}
            obj = research.normalize(key, raw)
            return obj, dict(
                count=research.validate(obj, previous),
                etag=tag,
                coverage={m["id"]: len(m["points"]) for m in obj},
                end=max(p[1] for m in obj for p in m["points"]),
            )

        update(key, fetch)


if __name__ == "__main__":
    update("prices", router)
    update("arenaHistory", historical)
