"""Read-only metadata, structured data, index and link graph checks."""

import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from urllib.robotparser import RobotFileParser

from report import BASE, CFG, ROOT, digest

SCHEMA = {
    "LocalBusiness": "name address",
    "Organization": "name",
    "Article": "headline",
    "BlogPosting": "headline",
    "Service": "name",
    "FAQPage": "mainEntity",
    "BreadcrumbList": "itemListElement",
}


def nodes(obj):
    if isinstance(obj, list):
        for v in obj:
            yield from nodes(v)
    elif isinstance(obj, dict):
        if "@type" in obj:
            yield obj
        for v in obj.values():
            if isinstance(v, (list, dict)):
                yield from nodes(v)


def structured(doc, issue, identities):
    seen = set()
    types = set()
    for i, block in enumerate(doc.xpath('//script[@type="application/ld+json"]')):
        try:
            obj = json.loads(block.text or "")
            entries = list(nodes(obj))
            if not entries:
                raise ValueError("No typed entities")
        except (ValueError, RecursionError) as e:
            issue(
                "jsonld",
                "P1",
                f"block {i}: {e}",
                "Invalid structured data",
                "Review source with schema owner; preserve snapshot",
            )
            continue
        for n in entries:
            signature = digest(json.dumps(n, sort_keys=True))
            name = n["@type"]
            names = name if isinstance(name, list) else [name]
            if signature in seen:
                issue(
                    "schema-repeat",
                    "P3",
                    str(names),
                    "Repeated entity or reference",
                    "Inspect context before any decision",
                )
            seen.add(signature)
            for t in map(str, names):
                types.add(t)
                if t in SCHEMA:
                    for k in SCHEMA[t].split():
                        if not n.get(k) and len(n) > 2:
                            issue(
                                "schema-field",
                                "P3",
                                t + " / " + k,
                                "Incomplete entity or linked reference",
                                "Inspect graph manually",
                            )
            if n.get("@id"):
                for k in ("telephone", "priceRange", "address", "url", "headline"):
                    if k in n:
                        key = (str(n["@id"]), k)
                        value = json.dumps(n[k], sort_keys=True)
                        if identities.setdefault(key, value) != value:
                            issue(
                                "schema-conflict",
                                "P1",
                                str(key),
                                "Values differ for same @id",
                                "Check entity and source data with owner",
                            )
    return sorted(types)


def metadata(doc, url, issue, identities):
    titles = [
        e.text_content().strip() for e in doc.xpath("//title[not(ancestor::svg)]")
    ]
    title = next(iter(titles), "")
    meta = defaultdict(list)
    for e in doc.iter("meta"):
        meta[(e.get("name") or e.get("property") or "").lower()].append(
            e.get("content", "").strip()
        )
    desc = next(iter(meta["description"]), "")
    canon = doc.xpath('//link[@rel="canonical"]/@href')
    robots = ",".join(meta["robots"] + meta["googlebot"]).lower()
    noindex = bool(re.search(r"\b(noindex|none)\b", robots))
    if noindex or "nofollow" in robots:
        issue(
            "robots-directive",
            "P1" if url == BASE else "P3",
            robots,
            "Restricted indexing or following",
            "Confirm intent with owner",
        )
    if len(titles) != 1 or not title:
        issue(
            "title", "P1", titles, "Absent or multiple titles", "Review head template"
        )
    elif not 15 <= len(title) <= 70:
        issue(
            "title-length",
            "P3",
            len(title),
            "Potential snippet truncation or short title",
            "Review in SERP context",
        )
    if len(meta["description"]) != 1 or not desc:
        issue(
            "description",
            "P2",
            meta["description"],
            "Missing or repeated description",
            "Review metadata with editor",
        )
    if canon != [url]:
        issue(
            "canonical",
            "P1",
            canon,
            "Missing, multiple or non-self canonical",
            "Check preferred URL with owner",
        )
    missing = [
        k
        for k in [
            "og:title",
            "og:description",
            "og:url",
            "og:image",
            "og:type",
            "twitter:card",
            "twitter:title",
            "twitter:description",
            "twitter:image",
        ]
        if not any(meta[k])
    ]
    if missing:
        issue("social", "P3", missing, "Incomplete preview tags", "Review social cards")
    headings = list(doc.iter("h1", "h2", "h3", "h4", "h5", "h6"))
    ranks = [int(h.tag[1]) for h in headings]
    if (
        ranks.count(1) != 1
        or any(not h.text_content().strip() for h in headings)
        or any(b > a + 1 for a, b in zip([0] + ranks, ranks))
    ):
        issue(
            "headings",
            "P2",
            ranks,
            "Empty, skipped level or H1 count",
            "Review heading outline",
        )
    schema = structured(doc, issue, identities)
    if (
        url != BASE
        and not doc.xpath(
            '//*[contains(@class,"breadcrumb") or @aria-label="Breadcrumb"]'
        )
        and "BreadcrumbList" not in schema
    ):
        issue(
            "breadcrumb", "P3", "absent", "No breadcrumb detected", "Review navigation"
        )
    if not schema:
        issue(
            "schema-absent",
            "P3",
            "no typed JSON-LD",
            "May be intentional",
            "Owner review only",
        )
    return {
        "title": title,
        "description": desc,
        "canonical": next(iter(canon), ""),
        "robots": robots,
        "noindex": noindex,
        "headings": ranks,
        "schema": schema,
    }


def indexing(site, report):
    pages = report.data["pages"]
    robots = site / "robots.txt"
    raw = robots.read_text() if robots.exists() else ""
    if (
        not re.search(r"^User-agent:", raw, re.IGNORECASE | re.MULTILINE)
        or BASE + "sitemap.xml" not in raw
    ):
        report.add(
            BASE + "robots.txt",
            "robots",
            "P1",
            "Missing directives/sitemap",
            "Project policy incomplete",
            "Check host-root robots and project file",
        )
    parser = RobotFileParser()
    parser.parse(raw.splitlines())
    valid = set()
    for u, p in pages.items():
        allowed = parser.can_fetch("Googlebot", u)
        if not allowed:
            report.add(
                u,
                "robots-block",
                "P1",
                "Googlebot",
                "Project policy blocks path",
                "Check actual host rules",
            )
        p["indexable"] = (
            allowed
            and not p["noindex"]
            and u != BASE + "404.html"
            and p["canonical"] == u
        )
        if p["indexable"]:
            valid.add(u)
    try:
        root = ET.parse(site / "sitemap.xml").getroot()
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        locs = [e.findtext(ns + "loc", "").strip() for e in root]
        if root.tag != ns + "urlset" or not locs or "" in locs:
            raise ValueError("Invalid urlset/loc")
    except (ET.ParseError, OSError, ValueError) as e:
        report.add(
            BASE + "sitemap.xml",
            "sitemap",
            "P1",
            e.strerror if isinstance(e, OSError) else e,
            "Missing or malformed XML",
            "Review Jekyll sitemap template",
        )
        return
    counts = Counter(locs)
    for u, p in pages.items():
        p["in_sitemap"] = counts[u] > 0
    for u in sorted(valid | set(locs)):
        if counts[u] != 1 or u not in valid:
            report.add(
                u,
                "sitemap-url",
                "P2",
                f"locs={counts[u]}, eligible={u in valid}",
                "Mismatch with rendered inventory",
                "Review canonical, directives and source list",
            )


def graph(report, bodies, deep):
    pages = report.data["pages"]
    depths = {BASE: 0}
    q = deque([BASE])
    while q:
        u = q.popleft()
        for v in pages.get(u, {}).get("links", []):
            if v not in depths:
                depths[v] = depths[u] + 1
                q.append(v)
    incoming = Counter(
        v
        for u, p in pages.items()
        for v in p["links"]
        if u != v and not u.endswith("/404.html")
    )
    seen = {}
    buckets = defaultdict(list)
    for u, p in pages.items():
        p.update(depth=depths.get(u), incoming=incoming[u])
        if p["canonical"]:
            other = seen.setdefault(("canonical", p["canonical"]), u)
            if other != u:
                report.add(
                    u,
                    "duplicate-canonical",
                    "P2",
                    other,
                    "Shared canonical",
                    "Verify preferred URLs with owner",
                )
        if not p["indexable"]:
            continue
        if u != BASE and not incoming[u]:
            report.add(
                u,
                "orphan",
                "P2",
                "0 inbound",
                "No internal path",
                "Review linking from pillar/hub",
            )
        elif u not in depths or depths[u] > CFG["max_depth"]:
            report.add(
                u,
                "depth",
                "P3",
                depths.get(u),
                "Deep or isolated cluster",
                "Review navigation",
            )
        for k in ("title", "description"):
            val = p[k].casefold()
            other = seen.setdefault((k, val), u)
            if val and other != u:
                report.add(
                    u,
                    "duplicate-" + k,
                    "P2",
                    other,
                    "Shared metadata",
                    "Review matching pages",
                )
        if not deep:
            continue
        words = bodies[u].casefold().split()
        if len(words) < 40:
            continue
        key = digest(" ".join(words))
        other = seen.setdefault(("body", key), u)
        if other != u:
            report.add(
                u,
                "duplicate-content",
                "P2",
                other,
                "Same normalized main text",
                "Compare editorial intent",
            )
            continue
        # Bottom-k shingle sketch. Bound candidate work on repetitive templates.
        sketch = set(
            sorted({digest(" ".join(words[i : i + 5])) for i in range(len(words) - 4)})[
                :96
            ]
        )
        for token in sorted(sketch)[:6]:
            for other, prev in buckets[token]:
                similarity = len(sketch & prev) / len(sketch | prev)
                if similarity >= 0.8:
                    report.add(
                        u,
                        "near-duplicate",
                        "P3",
                        f"{other} {similarity:.2f}",
                        "Shared five-word sequences",
                        "Compare main copy and template",
                        key="nearest",
                    )
            if len(buckets[token]) < 20:
                buckets[token].append((u, sketch))
    path = ROOT / "KEYWORD-MATRIX.csv"
    if path.exists():
        with path.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                word = " ".join(row["Keyword"].lower().split())
                u = row["Target URL"]
                other = seen.setdefault(("keyword", word), u)
                if (
                    u in pages
                    and word
                    and (other != u or row["Cannibalization"].strip())
                ):
                    report.add(
                        u,
                        "keyword-overlap",
                        "P3",
                        word + " " + (row["Cannibalization"] or other),
                        "Keyword matrix overlap",
                        "Verify intent and search data before editing",
                    )
