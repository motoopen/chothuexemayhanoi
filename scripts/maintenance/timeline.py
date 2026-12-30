"""Bounded per-mode snapshots. Avoid recording raw text or query strings in trend logs."""

import json
from collections import Counter
from datetime import datetime, timedelta
from html import escape

from report import CFG


def trends(report, out, history):
    data = report.data
    path = history.with_name("timeline.json") if history else None
    series = json.loads(path.read_text()) if path and path.exists() else []
    cutoff = datetime.fromisoformat(data["checked"]) - timedelta(
        days=CFG["history_days"]
    )
    series = [
        r
        for r in series
        if r["mode"] == data["mode"] and datetime.fromisoformat(r["checked"]) >= cutoff
    ]
    previous = {x["url"]: x for r in series for x in r["lighthouse"]}
    for row in data["lighthouse"]:
        old = previous.get(row["url"])
        if not old:
            continue
        for k, v in row["scores"].items():
            delta = old["scores"][k] - v
            if delta >= CFG["performance_drop"]:
                report.add(
                    row["url"],
                    "score-drop-" + k,
                    "P2",
                    f"{old['scores'][k]} → {v}",
                    "Lab regression or measurement noise",
                    "Repeat under comparable conditions",
                    key=k,
                )
    snap = {k: data[k] for k in ("mode", "checked", "sha", "lighthouse")}
    snap.update(
        pages=len(data["pages"]),
        indexable=sum(p["indexable"] for p in data["pages"].values()),
        links=sum(len(p["links"]) for p in data["pages"].values()),
        counts=Counter(
            v["priority"] for v in report.items.values() if v["status"] != "resolved"
        ),
    )
    series.append(snap)
    raw = json.dumps(series, ensure_ascii=False)
    (out / "timeline.json").write_text(raw)
    if path:
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(raw)
    html = """<!doctype html><meta charset=utf-8><title>Motoopen · 90 days</title>
<style>body{font:15px system-ui;color:#173448;margin:2em}th,td{padding:9px;text-align:left}tr:nth-child(even){background:#edf4f6}th{background:#12374d;color:white}td{max-width:44em;overflow-wrap:anywhere}</style>
<h1>Motoopen · 90 days</h1><a href="index.html">Dashboard</a> · <a href="timeline.json">JSON</a>
<table><tr><th>UTC</th><th>Mode</th><th>Pages</th><th>Indexable</th><th>Links</th><th>P0 / P1 / P2 / P3</th><th>Lighthouse · Perf / A11y / BP / SEO · LCP ms / CLS / TBT ms</th></tr>"""
    for row in reversed(series):
        counts = " / ".join(str(row["counts"].get(f"P{i}", 0)) for i in range(4))
        labs = []
        for lab in row["lighthouse"]:
            labs.append(
                escape(lab["url"])
                + " · "
                + " / ".join(map(str, lab["scores"].values()))
                + " · "
                + " / ".join(str(round(v, 3)) for v in lab["metrics"].values())
            )
        html += (
            "<tr>"
            + "".join(
                "<td>" + escape(str(row[k])) + "</td>"
                for k in ("checked", "mode", "pages", "indexable", "links")
            )
            + f"<td>{counts}</td><td>{'<br>'.join(labs)}</td></tr>"
        )
    (out / "trends.html").write_text(html + "</table>")
