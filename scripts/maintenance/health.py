"""Serial public HTTP sample. No authentication, forms, clicks or recursive crawl."""

import ipaddress
import socket
import time
from urllib.parse import urldefrag, urljoin, urlsplit

import requests
from report import BASE, CFG


def public(url):
    p = urlsplit(url)
    if (
        p.scheme not in ("http", "https")
        or not p.hostname
        or p.username is not None
        or p.port not in (None, 80, 443)
    ):
        raise ValueError("unsafe URL")
    if not all(
        ipaddress.ip_address(a[4][0]).is_global
        for a in socket.getaddrinfo(p.hostname, 443)
    ):
        raise ValueError("private address")


def fetch(url):
    public(url)
    with requests.get(
        url,
        timeout=CFG["timeout"],
        stream=True,
        allow_redirects=False,
        headers={"User-Agent": "MotoopenMaintenance/1.0"},
    ) as response:
        status = response.status_code
        body = next(response.iter_content(32768), b"") if status == 200 else b""
        return (
            status,
            response.headers.get("Location"),
            len(body),
            response.headers.get("Content-Type", ""),
            response.headers.get("Content-Length"),
        )


def probe(url, get=fetch, sleep=time.sleep):
    trace = []
    seen = set()
    for _ in range(7):
        if url in seen:
            return trace, "redirect-loop"
        seen.add(url)
        statuses = []
        trace.append({"url": url, "attempts": statuses})
        for n in range(CFG["attempts"]):
            sleep(CFG["interval"] if n == 0 else 2**n)
            try:
                code, location, size, mime, total = get(url)
                trace[-1].update(bytes_read=size, content_type=mime, length=total)
            except ValueError:
                return trace, "blocked"
            except (requests.RequestException, OSError) as e:
                code = type(e).__name__
            statuses.append(code)
            if (
                isinstance(code, int)
                and code < 500
                and code not in (403, 408, 429, 404)
            ):
                break
        if code in (301, 302, 303, 307, 308) and location:
            url = urldefrag(urljoin(url, location))[0]
            continue
        if code in (403, 429, 408) or not isinstance(code, int):
            return trace, "inconclusive"
        if code >= 500:
            return trace, "server-error"
        if code >= 300:
            return trace, "http-error"
        if code == 200 and not size:
            return trace, "empty"
        return trace, "redirect-chain" if len(trace) > 2 else "ok"
    return trace, "redirect-limit"


def rotate(seq, start, count):
    seq = sorted(seq)
    if not seq:
        return []
    i = (start * count) % len(seq)
    return (seq[i:] + seq[:i])[:count]


def health(report, files, seed):
    critical = [BASE + s for s in CFG["critical"]] + [urljoin(BASE, "/robots.txt")]
    urls = dict.fromkeys(critical)
    external = report.data.get("external", {})
    budget = CFG["http_budget"] - len(urls)
    urls.update(dict.fromkeys(rotate(external, seed, min(42, budget))))
    urls.update(
        dict.fromkeys(
            rotate(
                [
                    u
                    for u in files
                    if u not in urls
                    and not u.endswith("/index.html")
                    and not u.endswith("/404.html")
                ],
                seed,
                CFG["http_budget"] - len(urls),
            )
        )
    )
    start = time.monotonic()
    for u in urls:
        if time.monotonic() - start > 540:
            break
        chain, result = probe(u)
        report.data["http"][u] = {
            "trace": chain,
            "result": result,
            "source": external.get(u),
        }
        end = chain[-1]
        code = next(iter(end["attempts"][-1:]), None)
        if u == urljoin(BASE, "/robots.txt") and code == 404:
            report.add(
                u,
                "root-robots",
                "P3",
                "HTTP 404",
                "Project file is not the host-root policy",
                "Confirm desired host policy; no automatic change",
            )
            continue
        if result != "ok":
            priority = "P2" if u.startswith(BASE) else "P3"
            if result in ("blocked", "inconclusive", "redirect-chain"):
                priority = "P3"
            elif u == BASE:
                priority = "P0"
            elif u in critical or "zalo.me/" in u or "maps.app.goo.gl/" in u:
                priority = "P1"
            report.add(
                u,
                result,
                priority,
                [s["attempts"] for s in chain],
                "HTTP response, provider policy or network",
                "Inspect redirect trace and repeat from another network",
                key="http",
            )
        elif len(end["attempts"]) > 1:
            report.add(
                u,
                "transient",
                "P3",
                end["attempts"],
                "Recovered after retry",
                "Monitor next cycle",
                key="retry",
            )
        if (
            str(end.get("content_type", "")).startswith("image/")
            and str(end.get("length")).isdigit()
            and int(end["length"]) > CFG["max_kib"] * 1024
        ):
            report.add(
                u,
                "remote-image-size",
                "P3",
                end["length"],
                "Large image",
                "Review compression",
            )
    report.data["http_planned"] = len(urls)
