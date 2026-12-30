"""Write only bot-owned P0/P1 tickets. No site text in issue Markdown."""

import json
import os
import re
import subprocess
from pathlib import Path


def api(endpoint, payload=None):
    command = ["gh", "api", endpoint]
    if payload is not None:
        command += [
            "--method",
            "PATCH" if endpoint.rsplit("/", 1)[-1].isdigit() else "POST",
            "--input",
            "-",
        ]
    return json.loads(
        subprocess.check_output(
            command, input=json.dumps(payload).encode() if payload else None
        )
    )


def sync(data, existing, link, send):
    mode = data["mode"]
    if mode not in ("health", "seo"):
        return
    prefix = f"[Motoopen {mode}] "
    index = {
        i["title"]: i
        for i in existing
        if i["user"]["login"] == "github-actions[bot]" and "pull_request" not in i
    }
    changes = 0
    for row in data["issues"]:
        if row["priority"] not in ("P0", "P1") or not re.fullmatch(
            "[0-9a-f]{20}", row["id"]
        ):
            continue
        title = prefix + row["id"]
        item = index.get(title)
        resolved = row["status"] == "resolved"
        if not item and not resolved:
            send(
                "",
                {
                    "title": title,
                    "body": f"{row['priority']} · See audit artifact for ID {row['id']}\n\n{link}",
                },
            )
            index[title] = {"state": "open"}
        elif item and ((item["state"] == "open") == resolved):
            send(
                "/" + str(int(item["number"])),
                {
                    "state": "closed" if resolved else "open",
                    "body": f"Latest verification · {link}",
                },
            )
        else:
            continue
        changes += 1
        if changes >= 10:
            break


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    run = int(os.environ["SOURCE_RUN"])
    endpoint = f"repos/{repo}/issues"
    existing = []
    for page in range(1, 101):
        batch = api(endpoint + f"?state=all&per_page=100&page={page}")
        existing.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Incomplete index; refusing writes")
    for path in Path(os.environ["REPORTS"]).glob("*/audit.json"):
        data = json.loads(path.read_text())
        if data["sha"] != os.environ["SOURCE_SHA"]:
            raise ValueError("SHA mismatch")
        sync(
            data,
            existing,
            f"https://github.com/{repo}/actions/runs/{run}",
            lambda suffix, p: api(endpoint + suffix, p),
        )


if __name__ == "__main__":
    main()
