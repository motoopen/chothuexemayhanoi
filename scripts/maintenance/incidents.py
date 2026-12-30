"""Write only bot-owned P0/P1 tickets. No site text in issue Markdown."""

import hashlib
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


def grouped(rows):
    groups = {}
    for row in rows:
        if row["priority"] not in ("P0", "P1") or not re.fullmatch(
            "[0-9a-f]{20}", row["id"]
        ):
            continue
        label = row.get("type", "")
        if not re.fullmatch(r"[a-z0-9-]+", label):
            yield row
            continue
        key = (row["priority"], label)
        groups.setdefault(key, []).append(row)
    for (severity, label), items in groups.items():
        active = [x for x in items if x["status"] != "resolved"]
        yield {
            "id": hashlib.sha256((severity + ":" + label).encode()).hexdigest()[:20],
            "type": label,
            "priority": severity,
            "count": len(active),
            "status": "open" if active else "resolved",
            "examples": [x["id"] for x in active[:5]],
        }


def sync(data, existing, link, send):
    mode = "seo" if data["mode"] == "regression" else data["mode"]
    if mode not in ("health", "seo"):
        return
    prefix = f"[Motoopen {mode}] "
    index = {
        i["title"]: i
        for i in existing
        if (i.get("user") or {}).get("login") == "github-actions[bot]"
        and "pull_request" not in i
    }
    changes = 0
    for row in grouped(data["issues"]):
        if row["priority"] not in ("P0", "P1") or not re.fullmatch(
            "[0-9a-f]{20}", row["id"]
        ):
            continue
        title = prefix + row["id"]
        summary = f"{row['priority']} · {row.get('type', 'incident')} · {row.get('count', 1)} active · IDs {', '.join(row.get('examples', [row['id']]))}"
        item = index.get(title)
        resolved = row["status"] == "resolved"
        if not item and not resolved:
            send(
                "",
                {
                    "title": title,
                    "body": f"{summary}\n\n{link}",
                },
            )
            index[title] = {"state": "open"}
        elif item and ((item["state"] == "open") == resolved):
            send(
                "/" + str(int(item["number"])),
                {
                    "state": "closed" if resolved else "open",
                    "body": f"{summary}\n\nLatest verification · {link}",
                },
            )
        else:
            continue
        changes += 1
        if changes >= 10:
            break


def main():
    config = json.loads(Path("config/maintenance/_policy.json").read_text())
    if config["issues"]["enabled"] is not True:
        return
    paths = list(Path(os.environ["REPORTS"]).glob("maintenance-*/audit.json"))
    if len(paths) != 1:
        raise ValueError("Expected one maintenance audit")
    data = json.loads(paths[0].read_text())
    if data["sha"] != os.environ["SOURCE_SHA"]:
        raise ValueError("SHA mismatch")
    if data["mode"] not in ("health", "seo", "regression"):
        return
    if not any(x["priority"] in ("P0", "P1") for x in data["issues"]):
        print("No P0/P1 incidents in this audit.")
        return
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
    sync(
        data,
        existing,
        f"https://github.com/{repo}/actions/runs/{run}",
        lambda suffix, p: api(endpoint + suffix, p),
    )


if __name__ == "__main__":
    main()
