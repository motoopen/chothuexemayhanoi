"""Publish only this run's already verified Git tree. No approvals or bypasses."""

import json
import os
import re
import subprocess
import time


def call(*args):
    return subprocess.check_output(list(args), text=True).strip()


def api(path, *args):
    return json.loads(
        call(
            "gh", "api", "repos/" + os.environ["GITHUB_REPOSITORY"] + "/" + path, *args
        )
    )


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def validate_pr(pr, repo, base, head, branch):
    require(pr["state"] == "open" and not pr["draft"], "PR not ready")
    require(pr["user"]["login"] == "github-actions[bot]", "Unexpected author")
    for side, name, sha in (("base", "main", base), ("head", branch, head)):
        actual = pr[side]
        require(
            actual["ref"] == name
            and actual["sha"] == sha
            and actual["repo"]["full_name"] == repo,
            "Stale or foreign PR",
        )
    require(pr["commits"] == 1 and 1 <= pr["changed_files"] <= 3, "Unexpected PR diff")
    require(
        pr["mergeable"] is True and pr.get("mergeable_state") == "clean",
        "Branch rules, checks or conflicts block merge",
    )


def publish():
    repo = os.environ["GITHUB_REPOSITORY"]
    base = os.environ["GITHUB_SHA"]
    digest = os.environ["DIGEST"]
    require(re.fullmatch("[0-9a-f]{64}", digest), "Invalid digest")
    auto = os.environ["AUTO_MERGE"] == "true"
    branch = "maintenance/verified-" + digest
    require(
        call("git", "rev-parse", "HEAD^") == base
        and api("commits/main")["sha"] == base,
        "Base changed",
    )
    pending = json.loads(
        call(
            "gh",
            "pr",
            "list",
            "--base",
            "main",
            "--state",
            "open",
            "--json",
            "headRefName",
        )
    )
    if any(p["headRefName"].startswith("maintenance/verified-") for p in pending):
        print("A maintenance PR is awaiting review. No duplicate.")
        return
    call("gh", "auth", "setup-git")
    ref = "refs/heads/" + branch
    if call("git", "ls-remote", "origin", ref):
        print("Patch previously proposed. Review original branch.")
        return
    head = call("git", "rev-parse", "HEAD")
    call("git", "push", "origin", "HEAD:" + ref)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
        f.write(
            f"Verified patch [{digest[:12]}](https://github.com/{repo}/compare/main...{branch}) · base {base}\n"
        )
    payload = {
        "base": "main",
        "head": branch,
        "title": "Motoopen verified maintenance " + digest[:12],
        "body": f"Base {base} · patch {digest}\n\n[Verification](https://github.com/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']})",
        "draft": not auto,
    }
    pr = json.loads(
        subprocess.check_output(
            [
                "gh",
                "api",
                "repos/" + repo + "/pulls",
                "--method",
                "POST",
                "--input",
                "-",
            ],
            input=json.dumps(payload).encode(),
        )
    )
    if not auto:
        return
    path = "pulls/" + str(int(pr["number"]))
    for _ in range(36):
        pr = api(path)
        if pr.get("mergeable_state") == "clean" or pr.get("mergeable") is False:
            break
        time.sleep(5)
    validate_pr(pr, repo, base, head, branch)
    require(api("commits/main")["sha"] == base, "New main; leave for review")
    result = api(
        path + "/merge",
        "--method",
        "PUT",
        "-f",
        "sha=" + head,
        "-f",
        "merge_method=merge",
    )
    require(result.get("merged") is True, "GitHub did not merge")
    sha = result["sha"]
    require(re.fullmatch("[a-f0-9]{40}", sha), "Invalid merge SHA")
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        print("merged=" + sha, file=f)
        print("head=" + head, file=f)


if __name__ == "__main__":
    publish()
