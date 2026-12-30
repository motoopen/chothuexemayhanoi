"""MOTOOPEN AUTO MAINTENANCE & SELF-HEALING SEO V2.0 (read only)."""

import argparse
import os
import time
from pathlib import Path

from browser import exercise, lighthouse, samples, serve
from guardrails import compare_pages, homepage, recommendations, seo_losses
from health import health
from report import BASE, CFG, Report
from scan import inventory, scan
from timeline import trends


def regression(before, after, strict=False):
    old = before.data["pages"]
    new = after.data["pages"]
    for u, loss in seo_losses(old, new):
        after.add(
            u,
            "seo-loss",
            "P1",
            loss,
            "Lost SEO or navigation signals",
            "Review before merging",
            key="loss",
        )
    for u in old.keys() - new.keys():
        after.add(
            u,
            "removed",
            "P1",
            u,
            "Page disappeared from build",
            "Confirm path and permalink",
        )
    return sorted(
        i
        for i, r in after.items.items()
        if i not in before.items and (strict or r["priority"] in ("P0", "P1", "P2"))
    )


FILTERS = {
    "images": {
        "missing-image",
        "alt",
        "dimensions",
        "hero-lazy",
        "lazy",
        "format",
        "responsive",
        "image-size",
        "image-duplicate",
        "missing-asset",
    },
    "links": {
        "case",
        "missing-asset",
        "broken-link",
        "base-path",
        "fragment",
        "paragraph-links",
        "mixed",
        "url",
        "insecure",
        "empty-link",
        "empty-file",
        "phone",
        "cta-target",
        "cta-absent",
    },
    "schema": {
        "jsonld",
        "schema-absent",
        "schema-field",
        "schema-conflict",
        "schema-repeat",
    },
    "graph": {
        "orphan",
        "depth",
        "hub",
        "keyword-overlap",
        "duplicate-content",
        "near-duplicate",
    },
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "mode",
        choices=[
            "health",
            "seo",
            "deep",
            "browser",
            "lighthouse",
            "all",
            "regression",
            *FILTERS,
        ],
    )
    p.add_argument("--visual", action="store_true")
    p.add_argument("--site", type=Path, default=Path("_site"))
    p.add_argument("--before", type=Path)
    p.add_argument("--history", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, default=int(time.time() // 604800))
    args = p.parse_args()
    mode = args.mode
    report = Report()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    report.data.update(mode=mode, seed=args.seed)
    files = {}
    if mode != "health":
        files = scan(args.site, report, mode in ("all", "deep", "graph"))
        recommendations(report)
        if mode in ("deep", "all", "seo", "graph"):
            import json

            (out / "suggestions.json").write_text(
                json.dumps(
                    report.data["link_suggestions"], ensure_ascii=False, indent=2
                )
            )
        if mode in FILTERS:
            report.items = {
                k: v for k, v in report.items.items() if v["type"] in FILTERS[mode]
            }
    if mode in ("health", "deep", "all"):
        health(report, files, args.seed)
    if mode in ("browser", "lighthouse", "deep", "all"):
        urls = samples(report.data["pages"], args.seed)
        with serve(args.site) as origin:
            if mode != "lighthouse":
                exercise(report, out, origin, urls, CFG["viewports"])
            if mode != "browser":
                lighthouse(report, out, origin, urls)
    fail = []
    if mode != "health" and not homepage(args.site):
        report.add(
            BASE,
            "home-lock",
            "P1",
            "Unexpected title/description",
            "Protected head changed",
            "Restore approved homepage metadata",
        )
        fail.append("home-lock")
    if mode == "regression":
        if not args.before:
            p.error("regression needs --before")
        before = Report()
        old = inventory(args.before)
        report.data["changed"] = [
            u
            for u in sorted(old.keys() | files.keys())
            if u not in old
            or u not in files
            or old[u].read_bytes() != files[u].read_bytes()
        ]
        if report.data["changed"]:
            scan(args.before, before)
            compare_pages(old, files, report.data["changed"], report)
            fail.extend(regression(before, report))
            if args.visual:
                from visual import compare_visual

                common = before.data["pages"].keys() & report.data["pages"].keys()
                urls = [u for u in samples(common, args.seed) if u in common]
                extra = [
                    u for u in report.data["changed"] if u in common and u not in urls
                ]
                compare_visual(
                    args.before, args.site, urls + extra[:2], out / "visual", report
                )
        report.data["regressions"] = fail
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
                f.write(
                    f"Changed outputs: {len(report.data['changed'])}; new P0–P2: {len(fail)}\n"
                )
    # Only reconcile like-for-like, complete samples. Never close issues on sample rotation.
    complete = mode == "seo" or (
        mode == "health" and len(report.data["http"]) == report.data["http_planned"]
    )
    trends(report, out, args.history if complete or mode == "deep" else None)
    report.save(out, args.history, complete)
    if fail:
        raise SystemExit(f"Regression: {len(fail)} new P0-P2 findings")
    if mode == "health" and not complete:
        raise SystemExit("Incomplete HTTP inventory")


if __name__ == "__main__":
    main()
