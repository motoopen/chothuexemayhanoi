"""Synthetic fixtures only. Run with unittest discover -s scripts/maintenance."""

import hashlib
import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from browser import exercise, serve
from fix import correct, discover, enabled, plan, prepare
from health import probe, public, rotate
from report import BASE, CFG, Report
from run import regression
from scan import PREFIX, scan
from triage import eligible

TEST_POLICY = dict(
    CFG["fix"],
    enabled=True,
    kill=False,
    assets=[],
    landing=[],
    discover=["image-case", "sitemap-landing"],
)


class Fixtures(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.site = Path(tmp.name)
        self.page("", "<h1>Welcome</h1>")

    def page(self, path, html, canonical=True):
        head = f'<link rel="canonical" href="{BASE + path}">' if canonical else ""
        (self.site / (path or "index.html")).write_text(
            f"<title>Sample fixture page</title>{head}<main>{html}</main>"
        )

    def audit(self):
        r = Report()
        scan(self.site, r, True)
        return r

    def check(self, html, kind):
        self.page("", html)
        self.assertIn(kind, {i["type"] for i in self.audit().items.values()})

    def test_broken(self):
        self.check('<a href="missing.html">link</a>', "broken-link")

    def test_image(self):
        self.check('<img src="./missing.png">', "missing-asset")

    def test_picture_responsive_fallback(self):
        self.page(
            "",
            '<picture><source type="image/webp" srcset="small.webp 320w, big.webp 600w">'
            '<img width="600" height="600" alt="Bike" src="bike.jpg"></picture>'
            '<img width="600" height="600" alt="Other" src="other.jpg">',
        )
        items = self.audit().items.values()
        for kind in ("format", "responsive"):
            self.assertEqual([x["evidence"] for x in items if x["type"] == kind],
                             ["img 1: other.jpg"])
        self.assertTrue(any(x["type"] == "missing-asset" and "small.webp" in x["evidence"]
                            for x in items))

    def test_jsonld(self):
        self.check('<script type="application/ld+json">{</script>', "jsonld")

    def test_duplicate(self):
        self.page("test.html", "other")
        self.check("home", "duplicate-title")

    def test_canonical(self):
        self.page("test.html", "other", False)
        self.check("home", "canonical")

    def test_orphan(self):
        self.page("test.html", "other")
        self.check("home", "orphan")

    def test_sitemap(self):
        (self.site / "sitemap.xml").write_text("<oops>")
        self.check("home", "sitemap")

    def test_base(self):
        self.check('<a href="/foo/">x</a>', "base-path")

    def test_fragment(self):
        self.check('<a href="#absent">x</a>', "fragment")

    def test_case(self):
        self.page("Test.html", "other")
        self.check('<a href="test.html">x</a>', "case")

    def test_paragraph(self):
        self.check(
            f'<p><a href="{BASE}">a</a><a href="./">b</a></p>', "paragraph-links"
        )

    def test_mixed(self):
        self.check('<img src="http://example.org/a.jpg">', "mixed")

    def test_hero(self):
        self.check('<img class="hero" loading="lazy">', "hero-lazy")

    def test_schema_conflict(self):
        self.check(
            '<script type="application/ld+json">[{"@type":"Organization","@id":"X","telephone":"1"},{"@type":"Organization","@id":"X","telephone":"2"}]</script>',
            "schema-conflict",
        )

    def test_regression(self):
        old = self.audit()
        self.page("", '<a href="missing.html">oops</a>')
        self.assertTrue(regression(old, self.audit(), True))

    def test_regression_clean(self):
        self.assertFalse(regression(self.audit(), self.audit(), True))

    def test_lock(self):
        self.assertFalse(enabled(TEST_POLICY))

    def test_protected(self):
        with self.assertRaises(ValueError):
            plan(
                self.site,
                self.site,
                self.audit(),
                dict(TEST_POLICY, assets=[{"page": "index.html", "src": "x"}]),
            )

    def test_schema_untouched(self):
        schema = '<script type="application/ld+json">{"image":"old"}</script>'
        self.assertEqual(
            correct(schema + '<img src="old">', "old", "new"),
            schema + '<img src="new">',
        )
        with self.assertRaises(ValueError):
            correct('<!-- <img src="old"> -->', "old", "new")

    def setup_fix(self):
        old = PREFIX + "assets/images/car.jpg"
        self.page("cars.html", f'<img src="{old}">')
        folder = self.site / "assets/images"
        folder.mkdir(parents=True)
        (folder / "Car.jpg").write_bytes(b"fixture")
        return dict(TEST_POLICY, assets=[{"src": old, "page": "cars.html"}])

    @unittest.skipUnless(shutil.which("jekyll"), "Jekyll integration")
    def test_proposal_in_disposable_repository(self):
        policy = self.setup_fix()
        policy.update(enabled=True, kill=False)
        src = policy["assets"][0]["src"]
        policy["assets"] = []
        self.page("cars.html", f'<img alt="Car" width="50" height="50" src="{src}">')
        (self.site / "index.html").write_text(
            '<title>Fixture home</title><meta name="description" content="Fixture"><h1>Welcome</h1>'
        )
        (self.site / "scripts").mkdir()
        (self.site / "scripts/run_qa.sh").write_text(
            'set -eu\ngrep -q "Car.jpg" "$1/cars.html"\n'
        )

        def local(*args):
            return (
                subprocess.check_output(["git", *args], cwd=self.site).decode().strip()
            )

        local("init", "-q")
        local("add", "--", ".")
        local(
            "-c",
            "user.name=fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "fixture",
        )
        sha = local("rev-parse", "HEAD")
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            with (
                patch("fix.ROOT", self.site),
                patch.dict(
                    CFG,
                    fix=policy,
                    home_title="Fixture home",
                    home_description_sha256=hashlib.sha256(b"Fixture").hexdigest(),
                ),
                patch.dict(
                    "os.environ",
                    MAINTENANCE_FIX="approved",
                    GITHUB_REF="refs/heads/main",
                    GITHUB_EVENT_NAME="workflow_run",
                    MAINTENANCE_KILL="off",
                    SOURCE_EVENT="schedule",
                    SOURCE_SHA=sha,
                    GITHUB_STEP_SUMMARY="",
                    GITHUB_SHA=sha,
                    GITHUB_OUTPUT=str(out / "outputs"),
                ),
            ):
                prepare(out)
            self.assertEqual((out / "base.txt").read_text(), sha)
            self.assertEqual(local("diff", "--name-only"), "cars.html")
            self.assertTrue((out / "fix.patch").is_file())
            self.assertEqual(local("rev-parse", "HEAD"), sha)

    def test_discover_case(self):
        fixture = self.setup_fix()
        report = self.audit()
        proposed = discover(
            self.site, self.site, report, dict(TEST_POLICY, assets=[], landing=[])
        )
        self.assertEqual(proposed["assets"], fixture["assets"])
        (self.site / "assets/images/CAR.jpg").write_bytes(b"ambiguous")
        self.assertEqual(
            discover(self.site, self.site, self.audit(), TEST_POLICY)["assets"], []
        )

    def test_no_auto_home_or_basename_guess(self):
        self.setup_fix()
        self.page("", f'<img src="{PREFIX}assets/images/car.jpg">')
        self.page("cars.html", f'<img src="{PREFIX}assets/images/moved/Car.jpg">')
        self.assertFalse(
            discover(self.site, self.site, self.audit(), TEST_POLICY)["assets"]
        )

    def test_fix_unique(self):
        policy = self.setup_fix()
        result = plan(self.site, self.site, self.audit(), policy)
        self.assertIn("Car.jpg", result[self.site / "cars.html"])

    def test_wrong_target(self):
        policy = self.setup_fix()
        (self.site / "assets/images/CAR.jpg").write_bytes(b"fixture")
        with self.assertRaises(ValueError):
            plan(self.site, self.site, self.audit(), policy)

    def test_fix_sitemap(self):
        self.page("cars.html", "cars")
        (self.site / "sitemap.xml").write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'
            + BASE
            + "</loc></url></urlset>"
        )
        r = self.audit()
        path = self.site / "sitemap.xml"
        path.write_text('assign landing_urls = "/"')
        discovered = discover(self.site, self.site, r, TEST_POLICY)
        self.assertEqual(discovered["landing"], ["/cars.html"])
        result = plan(self.site, self.site, r, discovered)
        self.assertIn("/,/cars.html", result[path])

    def test_history(self):
        r = self.audit()
        same = self.audit()
        same.reconcile(r.items)
        self.assertEqual({x["status"] for x in same.items.values()}, {"existing"})
        empty = Report()
        empty.reconcile(same.items)
        self.assertEqual({x["status"] for x in empty.items.values()}, {"resolved"})
        r.reconcile(empty.items)
        self.assertEqual({x["status"] for x in r.items.values()}, {"recurring"})

    def test_html_escape(self):
        r = Report()
        r.add(BASE, "fixture", "P2", "<script>alert(1)</script>", "a", "b")
        with patch.dict("os.environ", GITHUB_STEP_SUMMARY=""):
            r.save(self.site)
        self.assertNotIn("<script>alert", (self.site / "index.html").read_text())

    @unittest.skipUnless(
        importlib.util.find_spec("playwright"), "browser dependency not installed"
    )
    def test_mobile_overflow(self):
        self.page("", '<p style="width:900px">overflow</p>')
        r = Report()
        with serve(self.site) as origin:
            exercise(r, self.site, origin, [BASE], [320])
        self.assertIn("overflow", r.data["browser"][0]["faults"])
        self.assertTrue(list(self.site.glob("*.png")))


class IncidentTests(unittest.TestCase):
    def test_auto_event_guard(self):
        with patch.dict(
            "os.environ",
            MAINTENANCE_FIX="approved",
            MAINTENANCE_KILL="off",
            GITHUB_REF="refs/heads/main",
            GITHUB_EVENT_NAME="workflow_run",
            SOURCE_EVENT="schedule",
            SOURCE_SHA="abc",
            GITHUB_SHA="abc",
        ):
            self.assertTrue(enabled(TEST_POLICY))
            for override in (
                {"SOURCE_EVENT": "pull_request"},
                {"SOURCE_SHA": "old"},
                {"MAINTENANCE_KILL": "on"},
                {"GITHUB_REF": "refs/heads/other"},
                {"MAINTENANCE_FIX": "off"},
            ):
                with patch.dict("os.environ", **override):
                    self.assertFalse(enabled(TEST_POLICY))

    def test_triage_requires_current_report(self):
        data = {
            "mode": "seo",
            "sha": "current",
            "issues": [{"type": "case", "status": "new"}],
        }
        self.assertTrue(eligible(TEST_POLICY, data, "current"))
        with self.assertRaises(ValueError):
            eligible(TEST_POLICY, data, "old")
        self.assertFalse(eligible(dict(TEST_POLICY, kill=True), data, "current"))
        self.assertFalse(eligible(TEST_POLICY, dict(data, mode="health"), "current"))
        data["issues"][0]["status"] = "resolved"
        self.assertFalse(eligible(TEST_POLICY, data, "current"))

    def test_push_and_daily_share_ticket(self):
        from incidents import sync

        data = {
            "mode": "regression",
            "issues": [
                {"id": "b" * 20, "priority": "P0", "status": "new"},
                {"id": "c" * 20, "priority": "P2", "status": "new"},
            ],
        }
        calls = []
        sync(data, [], "url", lambda path, body: calls.append(body))
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["title"], "[Motoopen seo] " + "b" * 20)
        existing = [
            {
                "title": calls[0]["title"],
                "user": {"login": "github-actions[bot]"},
                "state": "open",
            }
        ]
        sync(
            dict(data, mode="seo"),
            existing,
            "url",
            lambda path, body: calls.append(body),
        )
        self.assertEqual(len(calls), 1)

    def test_ticket_lifecycle(self):
        from incidents import sync

        row = {"id": "a" * 20, "priority": "P1", "status": "new"}
        data = {"mode": "seo", "issues": [row, row]}
        calls = []

        def send(url, payload):
            calls.append((url, payload))

        sync(data, [], "url", send)
        self.assertEqual(len(calls), 1)
        ticket = {
            "number": 3,
            "title": calls[0][1]["title"],
            "user": {"login": "github-actions[bot]"},
            "state": "open",
        }
        data["issues"] = [row]
        sync(data, [ticket], "url", send)
        self.assertEqual(len(calls), 1)
        row.update(status="resolved")
        sync(data, [ticket], "url", send)
        self.assertEqual(calls[-1][1]["state"], "closed")
        ticket.update(state="closed")
        row.update(status="recurring")
        sync(data, [ticket], "url", send)
        self.assertEqual(calls[-1][1]["state"], "open")

    def test_fix_budget(self):
        with self.assertRaises(ValueError):
            plan(
                Path("/tmp"),
                Path("/tmp"),
                Report(),
                dict(TEST_POLICY, landing=["/x.html"] * 6),
            )

    def test_kill_switch(self):
        with patch.dict(
            "os.environ",
            MAINTENANCE_FIX="approved",
            GITHUB_REF="refs/heads/main",
            GITHUB_EVENT_NAME="workflow_dispatch",
        ):
            self.assertTrue(enabled(dict(TEST_POLICY, enabled=True, kill=False)))
            self.assertFalse(enabled(dict(TEST_POLICY, enabled=True, kill=True)))


class Network(unittest.TestCase):
    def simulate(self, answers):
        it = iter(answers)
        return probe(BASE, lambda u: (*next(it), 2, "html", 2), lambda t: None)

    def test_loop(self):
        self.assertEqual(self.simulate([(301, "/b"), (302, BASE)])[1], "redirect-loop")

    def test_chain(self):
        self.assertEqual(
            self.simulate([(301, "/b"), (302, "/c"), (200, None)])[1], "redirect-chain"
        )

    def test_status(self):
        for status, expected in [
            (403, "inconclusive"),
            (404, "http-error"),
            (500, "server-error"),
            (502, "server-error"),
            (503, "server-error"),
        ]:
            self.assertEqual(self.simulate([(status, None)] * 3)[1], expected)

    def test_retry(self):
        trace, result = self.simulate([(503, None), (200, None)])
        self.assertEqual((trace[0]["attempts"], result), ([503, 200], "ok"))

    def test_private(self):
        with self.assertRaises(ValueError):
            public("http://127.0.0.1/")

    def test_rotation(self):
        self.assertNotEqual(rotate(range(10), 0, 2), rotate(range(10), 1, 2))


if __name__ == "__main__":
    unittest.main()
