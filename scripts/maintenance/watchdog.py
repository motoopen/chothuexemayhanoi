"""Independent of Jekyll, audit dependencies, artifacts and cache."""

import json
import os
import subprocess
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path


def request(api, *args):
    return json.loads(
        subprocess.check_output(
            ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/" + api, *args]
        )
    )


def stale(runs, created, now):
    for mode, limit in (("health", 9), ("seo", 30), ("deep", 200)):
        last = max(
            [created]
            + [
                datetime.fromisoformat(r["created_at"])
                for r in runs
                if r["conclusion"] == "success"
                and r["display_title"] == "Motoopen " + mode
            ]
        )
        yield mode, (now - last).total_seconds() > limit * 3600


def probe(base):
    for delay in (0, 2, 5):
        time.sleep(delay)
        try:
            with urllib.request.urlopen(base, timeout=10) as response:
                if (
                    response.status == 200
                    and response.url == base
                    and response.read(4096).strip()
                ):
                    return True
        except OSError:
            pass
    return False


def ticket(key, failing, link, enabled):
    print(key, "ALERT" if failing else "OK")
    if not enabled:
        return
    title = "[Motoopen watchdog] " + key
    for page in range(1, 21):
        batch = request(
            f"issues?creator=github-actions%5Bbot%5D&state=all&per_page=100&page={page}"
        )
        item = next(
            (
                i
                for i in batch
                if i["title"] == title
                and (i.get("user") or {}).get("login") == "github-actions[bot]"
                and "pull_request" not in i
            ),
            None,
        )
        if item:
            if (item["state"] == "open") != failing:
                request(
                    "issues/" + str(int(item["number"])),
                    "-X",
                    "PATCH",
                    "-f",
                    "state=" + ("open" if failing else "closed"),
                    "-f",
                    "body=" + link,
                )
            return
        if len(batch) < 100:
            break
    else:
        raise ValueError("Incomplete ticket index")
    if failing:
        request("issues", "-X", "POST", "-f", "title=" + title, "-f", "body=" + link)


def main():
    config = json.loads(Path("config/maintenance/_policy.json").read_text())
    enabled = config["issues"]["enabled"] and os.getenv("ISSUES", "") in (
        "",
        "approved",
    )
    root = "https://github.com/" + os.environ["GITHUB_REPOSITORY"] + "/actions/runs/"
    if os.environ["GITHUB_EVENT_NAME"] == "workflow_run":
        run = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())[
            "workflow_run"
        ]
        if run["conclusion"] in ("skipped", "cancelled"):
            return
        key = run["name"]
        if run["display_title"] in (
            "Motoopen health",
            "Motoopen seo",
            "Motoopen deep",
            "Motoopen regression",
        ):
            key = run["display_title"]
        ticket(key, run["conclusion"] != "success", root + str(int(run["id"])), enabled)
        return
    link = root + os.environ["GITHUB_RUN_ID"]
    down = not probe(config["base"])
    ticket("homepage", down, link, enabled)
    audit = "actions/workflows/maintenance-audit.yml"
    runs = request(audit + "/runs?event=schedule&branch=main&per_page=100")[
        "workflow_runs"
    ]
    created = datetime.fromisoformat(
        request("actions/workflows/maintenance-watchdog.yml")["created_at"]
    )
    alerts = list(stale(runs, created, datetime.now(UTC)))
    for name, bad in alerts:
        ticket("stale " + name, bad, link, enabled)
    if down or any(bad for name, bad in alerts):
        raise SystemExit("Monitor detected incident")


if __name__ == "__main__":
    main()
