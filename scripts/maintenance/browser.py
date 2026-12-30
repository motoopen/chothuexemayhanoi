"""Isolated local Pages mount; no production clicks. LHCI results stay on disk."""

import json
import os
import shutil
import subprocess
import threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from health import rotate
from report import BASE, CFG, digest


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def serve(site):
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / urlsplit(BASE).path.strip("/")
        shutil.copytree(
            site, root, ignore=lambda d, n: [f for f in n if (Path(d) / f).is_symlink()]
        )
        with ThreadingHTTPServer(
            ("127.0.0.1", 0), partial(Quiet, directory=tmp)
        ) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                yield f"http://127.0.0.1:{server.server_port}/"
            finally:
                server.shutdown()


def samples(pages, seed):
    selected = [BASE] + ([BASE + "blog/"] if BASE + "blog/" in pages else [])
    for test in (
        lambda u: u.endswith(".html") and not u.endswith("404.html"),
        lambda u: "/blog/danh-muc/" in u,
        lambda u: "/blog/" in u and "/danh-muc/" not in u and u != BASE + "blog/",
    ):
        selected.extend(rotate([u for u in pages if test(u)], seed, 1))
    return selected


def local(origin, u):
    return origin + urlsplit(u).path[1:]


CHECK = r"""() => {
const faults={}, visible=e=>e && e.getBoundingClientRect().width>0 && e.getBoundingClientRect().height>0 && getComputedStyle(e).visibility==='visible';
const all=q=>[...document.querySelectorAll(q)].filter(visible);
const bound=e=>e.getBoundingClientRect(), label=e=>e.tagName+' '+e.className+' '+e.innerText?.slice(0,32);
if(document.documentElement.scrollWidth>innerWidth+1) faults.overflow=document.documentElement.scrollWidth;
if(!all('footer').length) faults.footer='missing';
if(!all('a[href^="tel:"],a[href*="zalo.me"]').length) faults.cta='no visible contact';
const header=document.querySelector('header');
if(!visible(header)||!['sticky','fixed'].includes(getComputedStyle(header).position)) faults.header='missing or not sticky';
const clipped=all('main p,main h1,main h2,main button,footer a').filter(e=>e.clientWidth && e.scrollWidth>e.clientWidth+3 && getComputedStyle(e).overflowX!=='auto');
if(clipped.length) faults.text=clipped.slice(0,4).map(label);
for(const q of ['header > *','.bottom-appbar > *','main .cta','footer .cta']) {
 const els=all(q).slice(0,40);
 els.forEach((e,i)=>els.slice(i+1).forEach(f=>{
 const a=bound(e),b=bound(f);
 if(!e.contains(f)&&Math.min(a.right,b.right)-Math.max(a.left,b.left)>4 && Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>4) faults.overlap=[label(e),label(f)];
 }));
}
const broken=all('img').filter(e=>e.currentSrc.startsWith(location.origin)&&e.complete&&!e.naturalWidth);
if(broken.length) faults.image=broken[0].currentSrc;
return faults;
}"""


def exercise(report, out, origin, urls, widths):
    from playwright.sync_api import Error, sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("CHROME_PATH") or None
        )
        for u in urls:
            for w in widths:
                page = browser.new_page(
                    viewport={"width": w, "height": 844},
                    service_workers="allow",
                    reduced_motion="reduce",
                )
                page.set_default_timeout(4000)
                errors = []
                page.context.route(
                    "**/*",
                    lambda r: (
                        r.continue_()
                        if r.request.url.startswith(origin)
                        else r.fulfill(status=204)
                    ),
                )
                page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
                page.on(
                    "console",
                    lambda msg, errors=errors: (
                        errors.append(msg.text) if msg.type == "error" else None
                    ),
                )
                page.on(
                    "response",
                    lambda res, errors=errors: (
                        errors.append(str(res.status) + " " + res.url)
                        if res.status >= 400
                        else None
                    ),
                )
                faults = {}
                try:
                    page.goto(local(origin, u), wait_until="load", timeout=20000)
                    page.wait_for_timeout(350)
                    faults.update(page.evaluate(CHECK))
                    page.evaluate("window.scrollTo(0,600)")
                    page.wait_for_timeout(300)
                    if page.evaluate(
                        "document.querySelector('header')?.getBoundingClientRect().bottom < 0"
                    ):
                        faults["sticky"] = "header scrolled away"
                    page.evaluate("window.scrollTo(0,0)")
                    button = page.locator("#hamburger")
                    if button.is_visible():
                        button.click()
                        page.wait_for_timeout(400)
                        if not page.evaluate(
                            "document.querySelector('#drawer[aria-hidden=false] a')?.getBoundingClientRect().width>0"
                        ):
                            faults["menu"] = "drawer did not open"
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(350)
                        if (
                            page.locator("#drawer").get_attribute("aria-hidden")
                            != "true"
                        ):
                            faults["menu"] = "drawer did not close"
                    elif w <= 430:
                        faults["menu"] = "missing hamburger"
                except Error as e:
                    faults["interaction"] = str(e)[:240]
                if errors:
                    faults["console"] = errors[:4]
                evidence = ""
                if faults:
                    evidence = f"{digest(u)}-{w}.png"
                    page.screenshot(path=out / evidence, animations="disabled")
                    for k, v in faults.items():
                        report.add(
                            u,
                            "browser-" + k,
                            "P1" if k in ("menu", "cta") else "P2",
                            f"{w}px {evidence}: {v}",
                            "Possible layout or runtime problem",
                            "Inspect screenshot and reproduce manually",
                            key=w,
                        )
                report.data["browser"].append(
                    {"url": u, "width": w, "faults": faults, "screenshot": evidence}
                )
                page.close()
        browser.close()


def lighthouse(report, out, origin, urls):
    folder = out.resolve() / "lhci"
    folder.mkdir(exist_ok=True)
    config = {
        "ci": {
            "collect": {
                "numberOfRuns": 1,
                "url": [local(origin, u) for u in urls],
                "settings": {
                    "chromeFlags": "--no-sandbox --disable-dev-shm-usage",
                    "blockedUrlPatterns": ["https://*"],
                    "onlyCategories": list(CFG["scores"]),
                },
            }
        }
    }
    (folder / "config.json").write_text(json.dumps(config))
    subprocess.run(
        ["lhci", "collect", "--config=config.json"], cwd=folder, check=True, timeout=600
    )
    for file in (folder / ".lighthouseci").glob("lhr-*.json"):
        result = json.loads(file.read_text())
        if result.get("runtimeError"):
            raise RuntimeError(result["runtimeError"])
        url = next(u for u in urls if local(origin, u) == result["requestedUrl"])
        scores = {
            k: round(result["categories"][k]["score"] * 100) for k in CFG["scores"]
        }
        metrics = {
            k: result["audits"][k]["numericValue"]
            for k in (
                "largest-contentful-paint",
                "cumulative-layout-shift",
                "total-blocking-time",
            )
        }
        report.data["lighthouse"].append(
            {"url": url, "scores": scores, "metrics": metrics}
        )
        for k, v in scores.items():
            if v < CFG["scores"][k]:
                report.add(
                    url,
                    "lh-" + k,
                    "P3",
                    v,
                    "Lab score below target",
                    "Inspect local Lighthouse report",
                    key="score",
                )
        for ext in (".json", ".html"):
            source = file.with_suffix(ext)
            if source.exists():
                source.replace(folder / (digest(url) + ext))
    if len(report.data["lighthouse"]) != len(urls):
        raise RuntimeError("Incomplete Lighthouse collection")
