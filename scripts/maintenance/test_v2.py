"""V2 failure paths. No real GitHub changes or Google credentials."""

import hashlib
import json
import os
import tempfile
import unittest
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from fix import check_render, plan
from guardrails import homepage, schema_paths, seo_losses
from incidents import grouped
from PIL import Image
from publish import publish, validate_pr
from report import BASE, CFG, Report
from search_console import collect
from timeline import trends
from visual import diff_images
from watchdog import stale


class Protection(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.head = '<title>Approved</title><meta name="description" content="test">'
        self.policy = {
            "home_title": "Approved",
            "home_description_sha256": hashlib.sha256(b"test").hexdigest(),
        }

    def test_title_and_description(self):
        page = self.root / "index.html"
        page.write_text(self.head)
        self.assertTrue(homepage(self.root, self.policy))
        for bad in (
            self.head.replace("Approved", "Changed"),
            self.head.replace("test", "different"),
            self.head * 2,
        ):
            page.write_text(bad)
            self.assertFalse(homepage(self.root, self.policy))

    def test_schema_paths(self):
        block = (
            '<script type="application/ld+json">{"@graph":[{"name":"before"}]}</script>'
        )
        self.assertEqual(
            list(schema_paths(block, block.replace("before", "after"))),
            ["JSON-LD[0] $.@graph[0].name"],
        )
        self.assertTrue(list(schema_paths(block, "<main></main>")))
        self.assertTrue(
            list(
                schema_paths(
                    '<span itemprop="price">1</span>', '<span itemprop="price">2</span>'
                )
            )
        )

    def test_meta_and_critical_loss(self):
        old = {
            BASE: {
                "title": "old",
                "description": "d",
                "canonical": BASE,
                "indexable": True,
                "in_sitemap": True,
                "links": [BASE + "dat-xe.html"],
            }
        }
        new = {BASE: {"noindex": True, "links": []}}
        losses = next(iter(seo_losses(old, new)))[1]
        self.assertEqual(
            set(losses),
            {
                "title",
                "description",
                "canonical",
                "protected homepage metadata",
                "indexability",
                "sitemap",
                "noindex",
                BASE + "dat-xe.html",
            },
        )

    def test_home_replacement_blocked(self):
        page = {"links": [], "title": "old", "description": "copy"}
        self.assertTrue(
            list(seo_losses({BASE: page}, {BASE: dict(page, title="change")}))
        )
        self.assertTrue(
            list(seo_losses({BASE: page}, {BASE: dict(page, description="change")}))
        )

    def test_reject_collateral_render(self):
        a, b = self.root / "a", self.root / "b"
        with patch.dict(CFG, self.policy):
            for d in (a, b):
                d.mkdir()
                (d / "index.html").write_text(self.head)
                (d / "other.html").write_text(d.name)
            with self.assertRaisesRegex(ValueError, "Unexpected rendered"):
                check_render(a, b, {"landing": [], "assets": []})

    def test_unique_image_and_duplicate_rejected(self):
        src = "/chothuexemayhanoi/assets/images/gone/a.jpg"
        (self.root / "cars.html").write_text(f'<img src="{src}">')
        img = self.root / "assets/images/a.jpg"
        img.parent.mkdir(parents=True)
        img.write_bytes(b"fixture")
        r = Report()
        r.data["pages"][BASE + "cars.html"] = {}
        policy = dict(
            CFG["fix"],
            discover=["unique-image-path"],
            assets=[{"page": "cars.html", "src": src}],
            landing=[],
        )
        self.assertIn(
            "images/a.jpg",
            plan(self.root, self.root, r, policy)[self.root / "cars.html"],
        )
        other = img.parent / "other/a.jpg"
        other.parent.mkdir()
        other.write_bytes(b"different")
        with self.assertRaises(ValueError):
            plan(self.root, self.root, r, policy)

    def test_visual_threshold(self):
        a, b, c = [self.root / n for n in ("before.png", "after.png", "diff.png")]
        Image.new("RGB", (10, 10), "white").save(a)
        Image.new("RGB", (10, 10), "black").save(b)
        self.assertEqual(diff_images(a, a, c), 0)
        self.assertEqual(diff_images(a, b, c), 1)
        self.assertTrue(c.exists())

    def test_trends_drop_and_expiry(self):
        hist = self.root / "cache/issues.json"
        for n, days in ((100, 100), (96, 7), (86, 0)):
            r = Report()
            r.data.update(
                checked=(datetime.now(UTC) - timedelta(days=days)).isoformat(),
                mode="deep",
                lighthouse=[
                    {"url": BASE, "metrics": {"lcp": 5}, "scores": {"performance": n}}
                ],
            )
            trends(r, self.root, hist)
        self.assertIn("score-drop-performance", [x["type"] for x in r.items.values()])
        self.assertEqual(len(json.loads((self.root / "timeline.json").read_text())), 2)

    def test_grouped_incidents(self):
        items = [
            {
                "priority": "P1",
                "type": "broken-link",
                "status": "new",
                "id": str(i) * 20,
            }
            for i in range(4)
        ]
        (group,) = list(grouped(items))
        self.assertEqual(group["count"], 4)
        items[0]["status"] = "resolved"
        self.assertEqual(next(grouped(items))["id"], group["id"])

    def test_watchdog_freshness(self):
        now = datetime.now(UTC)
        run = {
            "conclusion": "success",
            "display_title": "Motoopen health",
            "created_at": now.isoformat(),
        }
        self.assertEqual(
            dict(stale([run], now - timedelta(hours=32), now)),
            {"health": False, "seo": True, "deep": False},
        )


class Publishing(unittest.TestCase):
    def candidate(self):
        return {
            "base": {"repo": {"full_name": "a/b"}, "ref": "main", "sha": "base"},
            "head": {"repo": {"full_name": "a/b"}, "ref": "topic", "sha": "head"},
            "state": "open",
            "draft": False,
            "user": {"login": "github-actions[bot]"},
            "commits": 1,
            "changed_files": 1,
            "mergeable": True,
            "mergeable_state": "clean",
        }

    def test_nonbot_and_unverified_pr_blocked(self):
        pr = self.candidate()
        validate_pr(pr, "a/b", "base", "head", "topic")
        for bad in (
            {"draft": True},
            {"user": {"login": "other"}},
            {"mergeable_state": "blocked"},
            {"commits": 2},
            {"changed_files": 4},
            {"mergeable": False},
        ):
            with self.assertRaises(RuntimeError):
                validate_pr({**pr, **bad}, "a/b", "base", "head", "topic")
        with self.assertRaises(RuntimeError):
            validate_pr(pr, "a/b", "new", "head", "topic")
        with self.assertRaises(RuntimeError):
            validate_pr(pr, "a/b", "base", "foreign", "topic")

    def test_verified_merge_and_racing_main(self):
        pr = self.candidate()
        pr["head"]["ref"] = "maintenance/verified-" + "a" * 64

        def commands(*args):
            return {"HEAD^": "base", "HEAD": "head", "headRefName": "[]"}.get(
                args[-1], ""
            )

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(
                os.environ,
                GITHUB_REPOSITORY="a/b",
                GITHUB_SHA="base",
                GITHUB_RUN_ID="1",
                GITHUB_STEP_SUMMARY=tmp + "/summary",
                GITHUB_OUTPUT=tmp + "/out",
                DIGEST="a" * 64,
                AUTO_MERGE="true",
            ),
            patch("publish.call", commands),
            patch("publish.subprocess.check_output", return_value=b'{"number":1}'),
            patch("publish.api") as api,
        ):
            api.side_effect = [{"sha": "base"}, pr, {"sha": "other"}]
            with self.assertRaises(RuntimeError):
                publish()
            self.assertFalse(Path(tmp + "/out").exists())
            api.side_effect = [
                {"sha": "base"},
                pr,
                {"sha": "base"},
                {"merged": True, "sha": "b" * 40},
            ]
            publish()
            self.assertIn("head=head", Path(tmp + "/out").read_text())
            self.assertIn("sha=head", api.call_args.args)

    def test_search_console_read_only(self):
        rows = [
            {
                "keys": [BASE],
                "clicks": 20,
                "position": 2,
                "ctr": 0.2,
                "impressions": 100,
            }
        ]
        replies = [
            {"rows": rows},
            {"rows": [dict(rows[0], position=7)]},
            {
                "rows": [
                    {"keys": ["secret term", u], "impressions": 25}
                    for u in [BASE, BASE + "blog/"]
                ]
            },
            {"inspectionResult": {"indexStatusResult": {"verdict": "PASS"}}},
        ]

        class Session:
            def post(self, url, **options):
                assert url.startswith("https://") and not options["allow_redirects"]

                class Reply:
                    status_code = 200

                    def json(self):
                        return replies.pop(0)

                return Reply()

        data = collect(Session(), BASE, date(2026, 1, 1))
        self.assertEqual(data["review"], [BASE])
        self.assertEqual(len(data["overlap"]), 1)
        self.assertNotIn("secret term", json.dumps(data))
        self.assertEqual(data["inspection"][BASE], "PASS")
