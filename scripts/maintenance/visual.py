"""Compare deterministic local Chromium viewports in the same browser process."""

import os
from contextlib import ExitStack

from browser import local, serve
from PIL import Image, ImageChops
from report import CFG, digest


def diff_images(a, b, out):
    with Image.open(a) as left, Image.open(b) as right:
        delta = ImageChops.difference(left.convert("RGB"), right.convert("RGB"))
        mask = delta.convert("L").point(lambda v: 255 if v > 24 else 0)
        ratio = mask.histogram()[255] / (mask.width * mask.height)
        if ratio:
            delta.save(out)
        return ratio


def local_requests(origin):
    return lambda route: (
        route.continue_()
        if route.request.url.startswith(origin)
        else route.fulfill(status=204)
    )


def compare_visual(before, after, urls, out, report):
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    with ExitStack() as ctx:
        origins = [ctx.enter_context(serve(site)) for site in (before, after)]
        engine = ctx.enter_context(sync_playwright())
        browser = engine.chromium.launch(
            executable_path=os.getenv("CHROME_PATH") or None
        )
        for u in urls:
            for width in CFG["visual"]["widths"]:
                prefix = f"{digest(u)}-{width}"
                paths = [out / f"{prefix}-{k}.png" for k in ("before", "after", "diff")]
                for origin, path in zip(origins, paths[:2]):
                    page = browser.new_page(
                        viewport={"width": width, "height": 844},
                        color_scheme="light",
                        reduced_motion="reduce",
                        service_workers="block",
                    )
                    page.context.route("**/*", local_requests(origin))
                    response = page.goto(
                        local(origin, u), wait_until="load", timeout=20000
                    )
                    if not response or response.status != 200:
                        raise ValueError("Unable to render sample")
                    page.add_style_tag(
                        content="*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}"
                    )
                    page.evaluate("document.fonts.ready")
                    page.wait_for_timeout(400)
                    page.screenshot(path=path, animations="disabled")
                    page.close()
                ratio = diff_images(*paths)
                report.data.setdefault("visual", []).append(
                    {"url": u, "width": width, "ratio": ratio, "prefix": prefix}
                )
                if ratio > CFG["visual"]["max_changed_fraction"]:
                    report.add(
                        u,
                        "visual-change",
                        "P3",
                        f"{prefix} {ratio:.2%}",
                        "Viewport pixels changed",
                        "Review before, after and diff screenshots",
                        key=width,
                    )
                elif not ratio:
                    for path in paths[:2]:
                        path.unlink()
        browser.close()
