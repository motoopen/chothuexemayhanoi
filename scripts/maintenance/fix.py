"""Level 1 only. Prepare a verified patch in a disposable main checkout."""

import argparse
import hashlib
import os
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

from guardrails import homepage, schema_paths
from report import BASE, CFG, ROOT, Report
from run import regression
from scan import PREFIX, scan


def guard(ok, why):
    if not ok:
        raise ValueError(why)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def enabled(policy):
    return (
        policy["enabled"] is True
        and policy["kill"] is False
        and os.getenv("MAINTENANCE_FIX") == "approved"
        and os.getenv("GITHUB_REF") == "refs/heads/main"
        and os.getenv("MAINTENANCE_KILL", "off") == "off"
        and (
            os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch"
            or (
                os.getenv("GITHUB_EVENT_NAME") == "workflow_run"
                and os.getenv("SOURCE_EVENT") in {"push", "schedule"}
                and os.getenv("SOURCE_SHA") == os.environ.get("GITHUB_SHA")
                and bool(os.getenv("SOURCE_SHA"))
            )
        )
    )


class LiteralImages(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img" and [k for k, v in attrs].count("src") == 1:
            self.images.append(
                (self.getpos(), self.get_starttag_text(), dict(attrs)["src"])
            )


def correct(text, old, new):
    parser = LiteralImages()
    parser.feed(text)
    matches = [row for row in parser.images if row[2] == old]
    guard(len(matches) == 1, "Need one literal image")
    (line, col), tag, _ = matches[0]
    guard(
        "{" not in tag
        and tag.count(old) == 1
        and re.search(r'\ssrc=["\x27]' + re.escape(old) + r'["\x27]', tag),
        "Ambiguous markup",
    )
    offset = sum(map(len, text.splitlines(True)[: line - 1])) + col
    guard(text[offset : offset + len(tag)] == tag, "Offset mismatch")
    return text[:offset] + tag.replace(old, new) + text[offset + len(tag) :]


def plan(root, site, report, policy):
    changes = {}
    assets = [
        p.relative_to(root).as_posix()
        for p in (root / "assets/images").rglob("*")
        if p.is_file()
        and not p.is_symlink()
        and p.resolve().is_relative_to(root.resolve())
    ]
    pages = report.data["pages"]
    count = len(policy["assets"]) + len(policy["landing"])
    guard(count <= min(5, policy["max_changes"]), "Change budget")
    for record in policy["assets"]:
        page, old = record["page"], record["src"]
        guard(
            re.fullmatch("[a-z0-9-]+[.]html", page)
            and page not in ("index.html", "404.html")
            and BASE + page in pages,
            "Protected page",
        )
        guard(
            old.startswith(PREFIX + "assets/images/")
            and re.fullmatch(r"[a-zA-Z0-9_./-]+", old)
            and ".." not in old,
            "Not an image path",
        )
        name = old[len(PREFIX) :]
        guard(
            Path(name).suffix.lower() in (".jpg", ".png", ".jpeg", ".webp", ".avif"),
            "Protected asset",
        )
        guard(
            not (site / name).exists() and not (root / name).exists(), "Already exists"
        )
        matches = [a for a in assets if a.casefold() == name.casefold()]
        if not matches and (
            "unique-image-path" in policy["discover"] or record in CFG["fix"]["assets"]
        ):
            matches = [
                a
                for a in assets
                if Path(a).name.casefold() == Path(name).name.casefold()
            ]
        guard(
            len(matches) == 1
            and re.fullmatch(r"[a-zA-Z0-9_./-]+", matches[0])
            and (site / matches[0]).is_file(),
            "No unique verified target",
        )
        guard(
            (site / matches[0]).stat().st_size > 0
            and (root / matches[0]).read_bytes() == (site / matches[0]).read_bytes(),
            "Image not verified",
        )
        record["target"] = PREFIX + matches[0]
        path = root / page
        guard(not path.is_symlink(), "Symlink")
        changes[path] = correct(
            changes.get(path, path.read_text()), old, PREFIX + matches[0]
        )
    if policy["landing"]:
        path = root / "sitemap.xml"
        guard(not path.is_symlink(), "Symlink")
        text = path.read_text()
        m = re.search(r'assign landing_urls = "([^"]+)"', text)
        guard(m and text.count("assign landing_urls") == 1, "Unknown sitemap template")
        urls = m[1].split(",")
        for url in policy["landing"]:
            guard(
                re.fullmatch("/[a-z0-9-]+[.]html", url) and url not in urls,
                "Not a new static URL",
            )
            u = BASE + url[1:]
            guard(
                pages[u]["indexable"]
                and (root / url[1:]).is_file()
                and any(
                    r["type"] == "sitemap-url"
                    and r["url"] == u
                    and "locs=0" in r["evidence"]
                    for r in report.items.values()
                ),
                "Unverified page",
            )
            urls.append(url)
        changes[path] = text[: m.start(1)] + ",".join(urls) + text[m.end(1) :]
    guard(len(changes) <= min(3, policy["max_files"]), "File budget")
    return changes


def discover(root, site, report, policy):
    """Narrow automatic proposals. Revalidate each candidate against source and build."""
    result = dict(
        policy,
        assets=[dict(a) for a in policy["assets"]],
        landing=list(policy["landing"]),
    )
    files = {a["page"] for a in result["assets"]}
    if result["landing"]:
        files.add("sitemap.xml")
    for row in sorted(report.items.values(), key=lambda r: r["id"]):
        if len(result["assets"]) + len(result["landing"]) >= min(
            5, policy["max_changes"]
        ):
            break
        if not row["url"].startswith(BASE):
            continue
        page = row["url"][len(BASE) :]
        if not re.fullmatch("[a-z0-9-]+[.]html", page) or page in (
            "index.html",
            "404.html",
        ):
            continue
        if (row["type"] == "case" and "image-case" in policy["discover"]) or (
            row["type"] == "missing-asset" and "unique-image-path" in policy["discover"]
        ):
            target = page
            category = "assets"
            item = {"page": page, "src": row["evidence"]}
        elif (
            row["type"] == "sitemap-url"
            and "sitemap-landing" in policy["discover"]
            and row["evidence"] == "locs=0, eligible=True"
        ):
            target = "sitemap.xml"
            category = "landing"
            item = "/" + page
        else:
            continue
        if item in result[category] or len(files | {target}) > min(
            3, policy["max_files"]
        ):
            continue
        candidate = dict(policy, assets=[], landing=[])
        candidate[category] = [item]
        try:
            plan(root, site, report, candidate)
        except (OSError, ValueError, KeyError):
            continue
        files.add(target)
        if category == "assets":
            item.pop("target", None)
        result[category].append(item)
    return result


def check_render(before, after, policy):
    """Accept only the exact expected image substitutions and added sitemap locations."""
    from collections import Counter
    from xml.etree import ElementTree as ET

    guard(homepage(before) and homepage(after), "Homepage metadata is protected")
    allowed = {item["page"] for item in policy["assets"]}
    if policy["landing"]:
        allowed.add("sitemap.xml")

    def files(folder):
        return {
            f.relative_to(folder).as_posix(): f
            for f in folder.rglob("*")
            if f.is_file()
        }

    old, new = files(before), files(after)
    guard(old.keys() == new.keys(), "Unexpected URL change")
    changed = {n for n in old if old[n].read_bytes() != new[n].read_bytes()}
    guard(changed == allowed, "Unexpected rendered diff")
    for name in changed:
        if name == "sitemap.xml":

            def locs(file):
                return Counter(
                    e.text for e in ET.parse(file).getroot().findall("{*}url/{*}loc")
                )

            guard(
                locs(new[name])
                == locs(old[name]) + Counter(BASE + u[1:] for u in policy["landing"]),
                "Unexpected sitemap change",
            )
            continue
        left, right = old[name].read_text(), new[name].read_text()
        guard(not list(schema_paths(left, right)), "Structured data protected")
        expected = left
        for item in policy["assets"]:
            if item["page"] != name:
                continue
            src = item["src"]
            replacement = item["target"]
            guard((after / replacement[len(PREFIX) :]).is_file(), "Missing replacement")
            expected = correct(expected, src, replacement)
        guard(expected == right, "Non-image output changed")


def prepare(out):
    policy = CFG["fix"]
    guard(enabled(policy), "Fix disabled")
    sha = git("rev-parse", "HEAD").decode().strip()
    guard(
        sha == os.environ["GITHUB_SHA"] and not git("status", "--porcelain"),
        "Need clean dispatched main",
    )
    out.mkdir(parents=True, exist_ok=True)
    (out / "base.txt").write_text(sha)

    def build(name):
        site = out / name
        subprocess.run(["jekyll", "build", "-d", site], cwd=ROOT, check=True)
        r = Report()
        scan(site, r, True)
        r.save(out / (name + "-audit"))
        return site, r

    site, before = build("before")
    policy = discover(ROOT, site, before, policy)
    changes = plan(ROOT, site, before, policy)
    if not changes:
        print("No verified Level 1 changes. No branch or pull request needed.")
        return
    for path, text in changes.items():
        path.write_text(text)
    site, after = build("after")
    check_render(out / "before", site, policy)
    guard(not regression(before, after, True), "Regression")
    removed = before.items.keys() - after.items.keys()
    guard(
        len(removed) == len(policy["assets"]) + len(policy["landing"])
        and all(
            before.items[i]["type"] in ("missing-asset", "case", "sitemap-url")
            for i in removed
        ),
        "Unexpected impact",
    )
    subprocess.run(["bash", "scripts/run_qa.sh", site], cwd=ROOT, check=True)
    git("diff", "--check")
    guard(
        set(git("diff", "--name-only").decode().splitlines())
        == {p.name for p in changes},
        "Unexpected file",
    )
    for line in git("diff", "--numstat").decode().splitlines():
        plus, minus, _ = line.split("\t")
        guard(plus == minus and int(plus) <= 5, "Unexpected diff")
    patch = git("diff", "--no-ext-diff")
    guard(len(patch) < 65536, "Patch too large")
    (out / "fix.patch").write_bytes(patch)
    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
        f.write("auto_merge=" + str(policy.get("auto_merge") is True).lower() + "\n")
        f.write("digest=" + hashlib.sha256(patch).hexdigest() + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    prepare(parser.parse_args().output)
