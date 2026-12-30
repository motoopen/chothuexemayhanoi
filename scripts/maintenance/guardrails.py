"""Compare rendered head, structured data and important navigation. Never write site files."""

import hashlib
import json
import re

import yaml
from lxml import html
from report import BASE, CFG, ROOT


def homepage(site, policy=CFG):
    doc = html.document_fromstring((site / "index.html").read_text())
    titles = [e.text_content() for e in doc.xpath("//head/title")]
    descriptions = doc.xpath(
        '//head/meta[translate(@name,"ABCDEFGHIJKLMNOPQRSTUVWXYZ","abcdefghijklmnopqrstuvwxyz")="description"]/@content'
    )
    return (
        titles == [policy["home_title"]]
        and len(descriptions) == 1
        and hashlib.sha256(descriptions[0].encode()).hexdigest()
        == policy["home_description_sha256"]
    )


def fields(old, new, path="$"):
    if type(old) is not type(new):
        yield path
    elif isinstance(old, dict):
        for k in sorted(old.keys() | new.keys()):
            if k not in old or k not in new:
                yield path + "." + k
            else:
                yield from fields(old[k], new[k], path + "." + k)
    elif isinstance(old, list):
        if len(old) != len(new):
            yield path + ".length"
        for i, (a, b) in enumerate(zip(old, new)):
            yield from fields(a, b, f"{path}[{i}]")
    elif old != new:
        yield path


def structured(text):
    doc = html.document_fromstring(text or "<html></html>")
    blocks = []
    for e in doc.iter("script"):
        if (
            e.get("type", "").strip().lower().split(";")[0].strip()
            == "application/ld+json"
        ):
            blocks.append(e.text or "")
    inline = []
    for e in doc.xpath(
        "//*[@itemprop or @itemscope or @itemtype or @itemid or @itemref or @typeof or @vocab or @resource or @about or @property]"
    ):
        if (
            e.get("property", "").startswith(("og:", "article:", "twitter:", "fb:"))
            and e.tag == "meta"
        ):
            continue
        inline.append((e.tag, sorted(e.attrib.items()), e.text_content().strip()))
    return blocks, inline


def schema_paths(old, new):
    a, attrs = structured(old)
    b, other = structured(new)
    if attrs != other:
        yield "microdata/RDFa"
    if len(a) != len(b):
        yield "JSON-LD block count"
    for i, (left, right) in enumerate(zip(a, b)):
        if left == right:
            continue
        try:
            paths = list(fields(json.loads(left), json.loads(right)))
        except (ValueError, RecursionError):
            paths = ["invalid JSON"]
        for path in paths or ["raw text"]:
            yield f"JSON-LD[{i}] {path}"


def compare_pages(old, new, changed, report):
    for u in changed:
        if u.endswith("/index.html"):
            continue
        if not any(u in files and files[u].suffix == ".html" for files in (old, new)):
            continue
        left, right = (
            files[u].read_text() if u in files else "" for files in (old, new)
        )
        paths = list(schema_paths(left, right))
        if paths:
            report.data.setdefault("schema_changes", {})[u] = paths
            report.add(
                u,
                "schema-change",
                "P1",
                paths,
                "Structured fields changed",
                "Block merge and review source",
                key="protected",
            )


def seo_losses(before, after):
    important = {BASE + x for x in CFG["critical"]} | {
        BASE + "lienhe.html",
        BASE + "dichvu.html",
    }
    for url in before.keys() & after.keys():
        a, b = before[url], after[url]
        lost = []
        if url == BASE and (a.get("title"), a.get("description")) != (
            b.get("title"),
            b.get("description"),
        ):
            lost.append("protected homepage metadata")
        for key in ("title", "description", "canonical"):
            if a.get(key) and not b.get(key):
                lost.append(key)
        if a.get("indexable") and not b.get("indexable"):
            lost.append("indexability")
        if not a.get("noindex") and b.get("noindex"):
            lost.append("noindex")
        if a.get("in_sitemap") and not b.get("in_sitemap"):
            lost.append("sitemap")
        lost.extend(sorted((set(a["links"]) - set(b["links"])) & important))
        if lost:
            yield url, lost


def recommendations(report):
    pages = report.data["pages"]
    hubs = yaml.safe_load((ROOT / "_data/seo_hubs.yml").read_text())["hubs"]
    by_key = {h["key"]: h for h in hubs}
    targets = {}
    for file in [*(ROOT / "_posts").glob("*.md"), *(ROOT / "_guides").glob("*.md")]:
        slug = re.sub(r"^\d{4}-\d\d-\d\d-", "", file.stem)
        key = re.search(
            r"(?m)^seo_hub:\s*['\"]?([\w-]+)", file.read_text().split("\n---", 1)[0]
        )
        if key and key[1] in by_key:
            targets[BASE + "blog/" + slug + "/"] = by_key[key[1]]
    suggestions = []
    for u, p in pages.items():
        if not p.get("indexable"):
            continue
        if u in targets:
            hub = targets[u]
            for k in ("pillar_url", "silo_url"):
                dest = BASE + hub[k].lstrip("/")
                if (
                    dest in pages
                    and dest not in p.get("context_links", p["links"])
                    and dest != u
                ):
                    suggestions.append(
                        {
                            "from": u,
                            "to": dest,
                            "hub": hub["key"],
                            "reason": "missing " + k,
                        }
                    )
        if u != BASE and (
            not p["incoming"] or p["depth"] is None or p["depth"] > CFG["max_depth"]
        ):
            source = BASE + targets.get(u, {}).get("silo_url", "/blog/").lstrip("/")
            if source in pages and source != u and u not in pages[source]["links"]:
                suggestions.append({"from": source, "to": u, "reason": "orphan/depth"})
    report.data["link_suggestions"] = suggestions
