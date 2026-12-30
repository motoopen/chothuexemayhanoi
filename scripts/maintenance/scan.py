"""Resolve rendered Pages paths, including CSS dependencies, independent of network."""

import hashlib
import re
from collections import defaultdict
from urllib.parse import unquote, urljoin, urlsplit

import yaml
from lxml import html
from report import BASE, CFG, ROOT
from seo import graph, indexing, metadata

HOST = urlsplit(BASE).netloc
PREFIX = urlsplit(BASE).path
CONTACT = yaml.safe_load((ROOT / "_data/site.yml").read_text())["contact"]
CSS = re.compile(r"""(?:url\(\s*|@import\s+)['"]?([^)'"\s]+)""", re.IGNORECASE)
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg"}


def inventory(site):
    files = {}
    for f in sorted(site.rglob("*")):
        if f.is_file() and not f.is_symlink():
            name = f.relative_to(site).as_posix()
            files[BASE + name] = f
            if f.name == "index.html":
                files[BASE + name[:-10]] = f
    return files


def image_checks(doc, issue):
    for i, img in enumerate(doc.iter("img")):
        src = img.get("src", "")
        label = f"img {i}: " + src[:150]
        if not src and not img.get("srcset"):
            issue("missing-image", "P2", label, "No image URL", "Review image source")
        if "alt" not in img.attrib:
            issue(
                "alt",
                "P2",
                label,
                "No alt attribute",
                "Review alternative text or decorative role",
            )
        if not all(
            img.get(k, "").isdigit() and int(img.get(k)) > 0
            for k in ("width", "height")
        ):
            issue(
                "dimensions",
                "P3",
                label,
                "Missing intrinsic size",
                "Review layout reservation",
            )
        hero = img.get("fetchpriority") == "high" or any(
            "hero" in e.get("class", "") for e in [img, *img.iterancestors()]
        )
        lazy = img.get("loading") == "lazy"
        if hero and lazy:
            issue("hero-lazy", "P2", label, "Deferred hero", "Review LCP candidate")
        if not hero and i > 2 and not lazy:
            issue("lazy", "P3", label, "Possibly below fold", "Check initial viewport")
        if (
            int(img.get("width", "0") if img.get("width", "0").isdigit() else "0")
            >= 400
            or hero
        ):
            # lxml's HTML parser may nest img under the void source element.
            # Only look inside the owning picture, never an adjacent picture.
            variants = img.xpath("ancestor::picture[1]//source/@srcset")
            sources = " ".join([src, img.get("srcset", ""), *variants])
            if not re.search(r"\.(avif|webp)\b", sources, re.IGNORECASE):
                issue(
                    "format",
                    "P3",
                    label,
                    "No modern variant detected",
                    "Compare WebP/AVIF sizes",
                )
            if not img.get("srcset") and not any(v.strip() for v in variants):
                issue(
                    "responsive",
                    "P3",
                    label,
                    "Single image source",
                    "Review srcset and sizes",
                )


def inspect_files(files, report):
    seen = {}
    for url, f in files.items():
        if f.suffix.lower() not in IMAGES:
            continue
        size = f.stat().st_size
        if size > CFG["max_kib"] * 1024:
            report.add(
                url,
                "image-size",
                "P3",
                size,
                "Large image in bytes",
                "Test smaller variant",
            )
        key = hashlib.sha256(f.read_bytes()).hexdigest()
        if key in seen:
            report.add(
                url,
                "image-duplicate",
                "P3",
                seen[key],
                "Identical bytes",
                "Review usage; preserve originals",
            )
        seen[key] = url


def resolve(u, raw, asset, files, folded, issue, external, fragments):
    raw = raw.strip()
    if raw.startswith(("data:", "mailto:", "sms:", "blob:", "about:blank")):
        return
    if raw.lower().startswith("tel:"):
        if raw in ("tel:112", "tel:113", "tel:114", "tel:115"):
            return
        if re.sub(r"\D", "", raw).removeprefix("84").lstrip("0") != CONTACT[
            "phone_raw"
        ].lstrip("0"):
            issue("phone", "P1", raw, "Phone differs from source", "Owner verification")
        return
    try:
        absolute = urljoin(u, raw)
        parts = urlsplit(absolute)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            raise ValueError()
    except ValueError:
        issue("url", "P2", raw, "Invalid or unsupported URL", "Check markup")
        return
    if parts.scheme == "http":
        issue(
            "mixed" if asset else "insecure",
            "P2",
            raw,
            "Non-HTTPS reference",
            "Check HTTPS endpoint",
        )
    path = unquote(parts.path)
    if parts.netloc != HOST or not path.startswith(PREFIX):
        if parts.netloc == HOST and not path.startswith("/appthuexemay/"):
            issue(
                "base-path",
                "P2",
                raw,
                "Outside project root",
                "Verify relative_url or intentional sibling site",
            )
        if (
            parts.hostname == "zalo.me"
            and path.strip("/") != CONTACT["phone_raw"]
            or parts.hostname == "wa.me"
            and not re.fullmatch(r"/[1-9]\d{7,14}/?", path)
            or parts.hostname == "maps.app.goo.gl"
            and not path.strip("/")
        ):
            issue(
                "cta-target",
                "P1",
                raw,
                "Unexpected CTA path",
                "Verify destination with owner",
            )
        if not parts.username and not parts.password:
            external.setdefault(absolute.split("#")[0], u)
        return
    dest = BASE + path[len(PREFIX) :]
    if dest + "/" in files:
        dest += "/"
    if dest not in files:
        candidates = folded.get(dest.casefold())
        issue(
            "case" if candidates else ("missing-asset" if asset else "broken-link"),
            "P2" if asset else "P1",
            raw,
            "Missing local target",
            "Check " + str(candidates or "rendered path"),
        )
        return
    if not files[dest].stat().st_size:
        issue("empty-file", "P2", raw, "Zero bytes", "Verify build output")
    if dest.endswith("/index.html"):
        dest = dest[:-10]
    if parts.fragment and not asset:
        fragments.add((u, dest, unquote(parts.fragment).split(":~:")[0]))
    return dest


def scan(site, report, deep=False):
    files = inventory(site)
    if BASE not in files:
        raise ValueError("No built homepage")
    folded = defaultdict(list)
    for u in files:
        folded[u.casefold()].append(u)
    ids = {}
    external = {}
    fragments = set()
    bodies = {}
    identities = {}
    pages = report.data["pages"]
    inspect_files(files, report)
    for u, f in files.items():

        def issue(*args, u=u):
            report.add(u, *args)

        def ref(raw, asset=True, u=u):
            return resolve(u, raw, asset, files, folded, issue, external, fragments)

        if f.suffix == ".css":
            for raw in CSS.findall(
                re.sub(r"\/\*.*?\*\/", "", f.read_text(), flags=re.DOTALL)
            ):
                if not raw.startswith("#"):
                    ref(raw)
        if f.suffix != ".html" or u.endswith("/index.html"):
            continue
        raw = f.read_text()
        doc = html.document_fromstring(raw.strip() or "<html></html>")
        ids[u] = set(doc.xpath("//*[@id]/@id | //a/@name"))
        main = next(iter(doc.xpath("//main|//article")), doc)
        bodies[u] = " ".join(
            " ".join(
                main.xpath(".//text()[not(ancestor::script or ancestor::style)]")
            ).split()
        )
        if not bodies[u]:
            issue(
                "blank",
                "P1",
                "no text",
                "Empty rendered content",
                "Check templates and build",
            )
        page = pages[u] = metadata(doc, u, issue, identities)
        links = set()
        internal = set()
        contacts = set()
        for a in doc.iter("a", "area"):
            href = a.get("href", "")
            if not href:
                if not a.get("name"):
                    issue(
                        "empty-link",
                        "P2",
                        a.text_content().strip(),
                        "Empty href",
                        "Review intent",
                    )
                continue
            target = ref(href, False)
            if target:
                internal.add(a)
                if files[target].suffix == ".html":
                    links.add(target)
            for k in (
                "tel:",
                "zalo.me",
                "wa.me",
                "whatsapp.com",
                "maps.app.goo.gl",
                "google.com/maps",
            ):
                if k in href:
                    contacts.add(k)
        page["contacts"] = sorted(contacts)
        if u == BASE:
            for k in ("tel:", "zalo.me", "maps.app.goo.gl"):
                if k not in contacts:
                    issue(
                        "cta-absent",
                        "P1",
                        k,
                        "Missing primary contact",
                        "Review home CTA",
                    )
        page["links"] = sorted(links)
        page["context_links"] = sorted(
            {urljoin(u, a.get("href")) for a in main.iter("a") if a in internal}
        )
        for i, p in enumerate(doc.iter("p")):
            count = sum(a in internal for a in p.iter("a"))
            if count > 1:
                issue(
                    "paragraph-links",
                    "P3",
                    f"p[{i}] links={count}",
                    "Above one internal link",
                    "Editorial review",
                )
        if (
            u.startswith(BASE + "blog/")
            and u != BASE + "blog/"
            and "/danh-muc/" not in u
        ) and not any(
            a in internal for a in doc.xpath('//*[contains(@class,"hub-box")]//a')
        ):
            issue(
                "hub",
                "P3",
                "No internal hub-box link",
                "Guide or missing seo_hub",
                "Check hub mapping",
            )
        for src in doc.xpath(
            '//*[@src]/@src | //iframe/@data-src | //video/@poster | //link[@rel="stylesheet" or @rel="icon" or @rel="preload" or @rel="manifest" or @rel="apple-touch-icon"]/@href | //meta[@property="og:image" or @name="twitter:image"]/@content'
        ):
            ref(src)
        for srcset in doc.xpath("//@srcset"):
            for part in srcset.split(","):
                if part.strip():
                    ref(part.split()[0])
        for style in doc.xpath("//@style | //style/text()"):
            for src in CSS.findall(style):
                if not src.startswith("#"):
                    ref(src)
        image_checks(doc, issue)
    for u, v, fragment in sorted(fragments):
        if (
            v in ids
            and fragment
            and fragment.lower() != "top"
            and fragment not in ids[v]
        ):
            report.add(
                u,
                "fragment",
                "P2",
                v + "#" + fragment,
                "Anchor not in rendered HTML",
                "Check ID or dynamic anchor",
            )
    indexing(site, report)
    graph(report, bodies, deep)
    report.data["external"] = external
    return files
