"""MOTOOPEN AUTO MAINTENANCE & SELF-HEALING SEO V1.0 (read only)."""

import argparse
import os
import time
from pathlib import Path

from browser import exercise, lighthouse, samples, serve
from health import health
from report import CFG, Report
from scan import inventory, scan


def regression(before, after, strict=False):
    old = before.data["pages"]
    new = after.data["pages"]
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
            fail = regression(before, report)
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
    report.save(out, args.history, complete)
    if fail:
        raise SystemExit(f"Regression: {len(fail)} new P0-P2 findings")
    if mode == "health" and not complete:
        raise SystemExit("Incomplete HTTP inventory")


if __name__ == "__main__":
    main()
