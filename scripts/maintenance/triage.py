"""Read the trusted main audit to decide whether a separate rebuild is needed."""

import json
import os
from pathlib import Path


def eligible(policy, data, sha):
    if data["sha"] != sha:
        raise ValueError("Stale audit")
    if data["mode"] not in ("seo", "regression"):
        return False
    if policy["enabled"] is not True or policy["kill"] is not False:
        return False
    if policy["assets"] or policy["landing"]:
        return True
    return any(
        row["status"] != "resolved"
        and (
            (
                row["type"] == "missing-asset"
                and "unique-image-path" in policy["discover"]
            )
            or (row["type"] == "case" and "image-case" in policy["discover"])
            or (
                row["type"] == "sitemap-url"
                and "sitemap-landing" in policy["discover"]
                and row["evidence"] == "locs=0, eligible=True"
            )
        )
        for row in data["issues"]
    )


if __name__ == "__main__":
    policy = json.loads(Path("config/maintenance/_policy.json").read_text())["fix"]
    if os.environ["GITHUB_EVENT_NAME"] == "workflow_dispatch":
        run = policy["enabled"] is True and policy["kill"] is False
    else:
        paths = list(Path(os.environ["REPORTS"]).glob("maintenance-*/audit.json"))
        if len(paths) != 1:
            raise ValueError("Expected one completed maintenance report")
        run = eligible(
            policy, json.loads(paths[0].read_text()), os.environ["GITHUB_SHA"]
        )
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"run={str(run).lower()}", file=output)
    print(
        "Rebuild to verify candidates"
        if run
        else "No eligible Level 1 work in this audit"
    )
