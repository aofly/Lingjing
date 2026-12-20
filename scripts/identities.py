"""Exact identities only. Brand aliases are for navigation, never for merging legal roles."""

import hashlib
import re
import unicodedata
from collections import Counter, defaultdict

from sync import encode

ORG = {
    "meta ai": "Meta",
    "meta": "Meta",
    "meta-llama": "Meta",
    "z.ai (zhipu ai)": "Z.ai",
    "z.ai (zhipu)": "Z.ai",
    "zai": "Z.ai",
    "z-ai": "Z.ai",
    "x-ai": "xAI",
    "moonshotai": "Moonshot",
    "moonshot ai": "Moonshot",
    "mistralai": "Mistral AI",
    "mistral": "Mistral AI",
    "google deepmind": "Google",
    "qwen": "Alibaba",
    "microsoft research": "Microsoft",
    "alibaba cloud": "Alibaba",
    "bytedance-seed": "ByteDance",
    "stability-ai": "Stability AI",
    "stepfun": "StepFun",
}
for key in (
    "OpenAI",
    "Anthropic",
    "Tencent",
    "DeepSeek",
    "MiniMax",
    "Nvidia",
    "Google",
    "Amazon",
    "Alibaba",
    "Moonshot",
    "Mistral AI",
    "Microsoft",
    "xAI",
    "ByteDance",
    "Baidu",
    "Xiaomi",
    "IBM",
    "Cohere",
    "AMD",
):
    ORG[key.lower()] = key

# Flag identifies developer's home jurisdiction only, never a facility location.
FLAGS = dict.fromkeys(
    ("OpenAI", "Google", "Anthropic", "xAI", "Meta", "Nvidia", "Amazon", "Microsoft", "IBM", "AMD"), "us"
)
FLAGS.update(
    dict.fromkeys(
        (
            "DeepSeek",
            "MiniMax",
            "Alibaba",
            "Tencent",
            "Moonshot",
            "Z.ai",
            "ByteDance",
            "Baidu",
            "Xiaomi",
            "StepFun",
        ),
        "cn",
    )
)
FLAGS.update({"Mistral AI": "fr", "Cohere": "ca"})
MODE = re.compile(
    r"\s+\((?:low|medium|high|xhigh|max|minimal|thinking|non-thinking|no thinking|reasoning|no reasoning)\)$",
    re.I,
)


def brand(org):
    first = org.partition(",")[0].strip()
    return ORG.get(first.lower(), first)


def canonical(name):
    return re.sub(r"[-_\s]+", "", unicodedata.normalize("NFKC", name).casefold())


def enrich(models, shards, sources):
    lookup = defaultdict(list)
    aliases = defaultdict(set)
    permaslugs = {}
    for m in models:
        lookup[m["brand"], canonical(m["name"])].append(m)
    for source, rows in sources.items():
        duplicates = (
            Counter((r.get("boardDate"), next(iter(r["scores"])), r["org"], r["name"]) for r in rows)
            if source == "arena"
            else {}
        )
        for r in rows:
            name, org = r["name"], brand(r["org"])
            if not org or name == "other":
                continue
            if source == "arena" and duplicates[r["boardDate"], next(iter(r["scores"])), r["org"], name] > 1:
                continue
            if r.get("period") == "daily":
                if name in permaslugs:
                    r["model"] = permaslugs[name]
                continue
            base = MODE.sub("", name) if source in ("arena", "aa") else name.removesuffix(" (free)")
            key = (org, canonical(base))
            found = lookup[key]
            if len(found) > 1 or not key[1]:
                continue
            if not found:
                uid = hashlib.sha256(encode(["supplement", *key])).hexdigest()[:12]
                if uid in shards[uid[:2]]:
                    raise ValueError("Supplement ID collision")
                day = r.get("date", "") if source in ("aa", "eci") else ""
                model = dict(
                    id=uid,
                    name=base,
                    org=org,
                    brand=org,
                    date=day,
                    country="",
                    domain="",
                    weight=r.get("weight", ""),
                    frontier=False,
                )
                found.append(model)
                models.append(model)
                shards[uid[:2]][uid] = {"Model": base, "Organization": org, "Source": source}
            model = found[0]
            uid = r["model"] = model["id"]
            profile = shards[uid[:2]][uid]
            if name != model["name"]:
                aliases[uid].add(name)
            if source == "arena":
                lic = r["license"]
                if lic in ("MIT", "Apache 2.0", "Apache-2.0"):
                    r["weight"] = "Yes"
                elif lic == "Proprietary":
                    r["weight"] = "No"
                if profile.get("Source") == "arena":
                    profile["License"] = lic
                    model["weight"] = r.get("weight", "")
            if source == "prices":
                aliases[uid].update([r["route"], r["canonical"], r["card"]])
                if profile.get("Source") == "prices":
                    model["domain"] = (
                        "Language"
                        if r["inputs"] == ["text"] and r["outputs"] == ["text"]
                        else "Multimodal"
                        if len(r["inputs"]) > 1
                        else ""
                    )
                if model["weight"] and r["weight"] and model["weight"] != r["weight"]:
                    profile["Route weight"] = r["weight"]
                permaslugs[r["canonical"]] = uid
            if model["date"] and source == "arena":
                r["date"] = model["date"]
    for m in models:
        m["aliases"] = " ".join(sorted(aliases[m["id"]]))
    models.sort(key=lambda m: m["date"], reverse=True)
