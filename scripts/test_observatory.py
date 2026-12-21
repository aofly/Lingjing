"""Regression checks on committed observations, plus offline acquisition contracts."""

import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from catalog import WEB
from feeds import DATA, read, update, verified
from identities import canonical
from research import FILES, validate
from sync import Unavailable, aa, dataset, usage


class ResearchTests(unittest.TestCase):
    def test_independent_feeds(self):
        checks = read(DATA / "checks.json")
        for key in FILES:
            with self.subTest(key=key):
                obj = verified(key, checks)
                self.assertEqual(validate(obj, checks[key]), checks[key]["count"])
        with self.assertRaises(ValueError):
            validate([], {"coverage": {"centers": 3}})

    def test_previous_good_copy(self):
        with tempfile.TemporaryDirectory() as directory, patch("feeds.DATA", Path(directory)):
            update("test", lambda _: ([1, 2], {"count": 2}))
            update("test", lambda _: ([], {"count": 0}))
            checks = read(Path(directory) / "checks.json")
            self.assertEqual("failed", checks["test"]["status"])
            self.assertEqual([1, 2], verified("test", checks))

    def test_arena_projection(self):
        original = [r for r in dataset(DATA, "arena")["rows"] if "text_style_control" in r["scores"]]
        actual = read(WEB / "arena.json")
        self.assertEqual(len(actual), len(original))
        for a, b in zip(actual, original):
            for k in ("scores", "ranks", "name", "org", "license", "ci", "votes", "boardDate"):
                self.assertEqual(a[k], b[k])
        self.assertEqual(len({r["uid"] for r in actual}), len(actual))
        self.assertGreater(sum(bool(r["model"]) for r in actual) / len(actual), 0.95)
        for board in ("text", "text_style_control"):
            self.assertTrue((WEB / "arena-history" / (board + "3.json")).exists())

    def test_catalog_coverage(self):
        prices = read(WEB / "prices.json")
        by_route = {r["route"]: r for r in prices}
        for route in ("deepseek/deepseek-v4.1-flash-1214", "minimax/minimax-m4"):
            if route in by_route:
                uid = by_route[route]["model"]
                record = read(WEB / "profiles" / (uid[:2] + ".json"))[uid]
                self.assertEqual(canonical(record["Model"]), canonical(by_route[route]["name"]))
        self.assertGreater(len(prices), 100)
        for p in prices:
            for side in ("input", "output"):
                self.assertTrue(p[side] is None or p[side] >= 0)
        self.assertNotEqual(canonical("DeepSeek V4.1 Flash 1214"), canonical("DeepSeek V4.1 Flash 1017"))
        self.assertTrue(all(row["model"] for row in read(WEB / "usage.json") if row["period"] != "daily"))

    def test_aa_blocked_before_network(self):
        with patch.dict(os.environ, {"AA_API_KEY": "test"}, clear=True), patch("sync.api") as request:
            with self.assertRaises(Unavailable):
                aa()
            request.assert_not_called()

    def test_aa_free_shape(self):
        response = dict(
            tier="free",
            pagination=dict(page=1, has_more=False),
            intelligence_index_version=5,
            data=[
                dict(
                    name="Fixture",
                    id="test",
                    slug="test",
                    model_creator=None,
                    evaluations=dict(artificial_analysis_intelligence_index=10, other=None),
                    pricing={},
                    performance_v3=None,
                )
            ],
        )
        with (
            patch.dict(os.environ, {"AA_API_KEY": "test", "AA_PUBLIC_REDISTRIBUTION": "approved"}),
            patch("sync.api", return_value=response) as request,
        ):
            self.assertEqual(aa()[0][0]["scores"], {"artificial_analysis_intelligence_index": 10})
            self.assertTrue(request.call_args.args[0].endswith("/models/free?page=1"))

    def test_usage_bounds(self):
        from urllib.parse import parse_qs, urlsplit

        def respond(url, headers):
            query = parse_qs(urlsplit(url).query)
            first, last = [date.fromisoformat(query[k][0]) for k in ("start_date", "end_date")]
            self.assertLess((last - first).days, 366)
            rows = []
            for i in range((last - first).days + 1):
                for model in ["lab/test", "other"]:
                    rows.append(
                        dict(model_permaslug=model, date=str(first + timedelta(days=i)), total_tokens="20")
                    )
            return dict(
                meta=dict(start_date=str(first), end_date=str(last), version="v1", as_of=str(last)), data=rows
            )

        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test"}), patch("sync.api", side_effect=respond):
            rows, _, _ = usage({})
            self.assertEqual(len(rows), len({(r["date"], r["name"]) for r in rows}))
            prior = dict(version="v1", span=[rows[0]["date"], rows[-1]["date"]], rows=rows)
            with patch("sync.api", side_effect=respond) as recent:
                updated, _, _ = usage(prior)
                self.assertEqual(updated, rows)
                self.assertEqual(recent.call_count, 1)

    def test_interval_and_unit_bounds(self):
        for n, bounds in [(80, {"low": "81", "high": "92"}), (101, {}), (-1, {}), (float("nan"), {})]:
            with self.subTest(n=n), self.assertRaises(ValueError):
                validate([dict(id="trial", unit="%", points=[["test", "2025-12", n, bounds]])], {})

    def test_history_summaries(self):
        for path in (WEB / "arena-history").glob("*-podium.json"):
            full = read(path.with_name(path.name.replace("-podium", "")))
            self.assertEqual(read(path), [[day, rows[:3], len(rows)] for day, rows in full])

    def test_price_routes_and_names(self):
        from feeds import pricing
        from catalog import OUT

        records = read(WEB / "prices.json")
        catalog = read(OUT / "index.json")
        aliases = {r[0]: catalog["pool"][r[9]].split() for r in catalog["rows"]}
        for p in records:
            if p.get("model"):
                self.assertIn(p["route"], aliases[p["model"]])
                self.assertIn(p["canonical"], aliases[p["model"]])
        with self.assertRaises(ValueError):
            pricing('{"data":[]}')
