"""Arena's published Parquet exports. Never query the consumer leaderboard."""

import hashlib
import io
import json
import math
from collections import defaultdict
from datetime import date
from urllib.request import urlopen

REPO = "lmarena-ai/leaderboard-dataset"
MAIN = "text_style_control"
TEXT = (MAIN, "text")


def metadata():
    with urlopen("https://huggingface.co/api/datasets/" + REPO + "?blobs=true", timeout=40) as r:
        info = json.load(r)
    if "license:cc-by-4.0" not in info["tags"] or info["id"] != REPO:
        raise ValueError("Review Arena license")
    return info


def tables(info, history=False):
    import pyarrow.parquet as pq

    for file in info["siblings"]:
        path = file["rfilename"]
        config, _, name = path.partition("/")
        if history and config not in TEXT:
            continue
        if not name.startswith("full-" if history else "latest-") or not name.endswith(".parquet"):
            continue
        url = f"https://huggingface.co/datasets/{REPO}/resolve/{info['sha']}/{path}"
        with urlopen(url, timeout=150) as response:
            data = response.read()
        if file.get("lfs") and hashlib.sha256(data).hexdigest() != file["lfs"]["sha256"]:
            raise ValueError("Incomplete parquet")
        table = pq.read_table(io.BytesIO(data), filters=[("category", "=", "overall")] if history else None)
        yield config, table.to_pylist()


def latest(info):
    groups = defaultdict(list)
    for config, rows in tables(info):
        for r in rows:
            key = config if r["category"] == "overall" else config + "/" + r["category"]
            field = next(k for k in ("rating", "index_score", "score") if k in r)
            prefix = field if field == "rating" else field + "_ci"
            day = r["leaderboard_publish_date"]
            date.fromisoformat(day)
            lo, hi = r[prefix + "_lower"], r[prefix + "_upper"]
            ci = [lo, hi] if None not in (lo, hi) else None
            if ci and not lo <= hi:
                raise ValueError("Arena CI")
            n = r.get("vote_count", r.get("observation_count", r.get("session_count")))
            if n is not None and n < 0 or r["rank"] < 1:
                raise ValueError("Arena statistics")
            groups[key].append(
                dict(
                    name=r["model_name"],
                    org=r["organization"],
                    license=r["license"],
                    boardDate=day,
                    date="",
                    scores={key: r[field]},
                    ranks={key: int(r["rank"])},
                    ci=ci,
                    votes=n,
                    sessions=r.get("session_count"),
                    runs={},
                )
            )
    for key, rows in groups.items():
        if len({r["boardDate"] for r in rows}) != 1:
            raise ValueError("Mixed board dates")
        # Some published configurations have identical labels. Preserve both ranks.
        seen = defaultdict(int)
        for r in rows:
            label = r["org"] + "/" + r["name"]
            seen[label] += 1
            r["uid"] = label + "#" + str(seen[label])
        rows.sort(key=lambda r: r["ranks"][key])
    if len(groups[MAIN]) < 200 or "vision" not in groups or "agent" not in groups:
        raise ValueError("Incomplete Arena")
    return dict(groups)


def history(info):
    out = defaultdict(lambda: defaultdict(list))
    for config, rows in tables(info, True):
        for r in rows:
            day = r["leaderboard_publish_date"]
            date.fromisoformat(day)
            if not math.isfinite(r["rating"]) or r["rank"] < 1:
                raise ValueError("Invalid historical observation")
            out[config][day].append(
                [
                    r[k]
                    for k in (
                        "model_name",
                        "organization",
                        "rating",
                        "rank",
                        "rating_lower",
                        "rating_upper",
                        "vote_count",
                        "license",
                    )
                ]
            )
    if any(len(out[k]) < 150 for k in TEXT):
        raise ValueError("Incomplete history")
    return out
