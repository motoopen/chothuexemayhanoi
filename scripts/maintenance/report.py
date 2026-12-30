"""Offline output and history. Never interpret site text as markup."""

import csv
import hashlib
import html
import json
import os
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "config/maintenance/_policy.json").read_text())
BASE = CFG["base"]


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()[:20]


class Report:
    def __init__(self):
        self.now = datetime.now(UTC).isoformat(timespec="seconds")
        self.items = {}
        self.data = {
            "base": BASE,
            "checked": self.now,
            "sha": os.getenv("GITHUB_SHA", "local"),
            "pages": {},
            "http": {},
            "browser": [],
            "lighthouse": [],
        }

    def add(self, url, kind, priority, evidence, cause, action, key=None):
        evidence = str(evidence)[:500]
        ident = digest(
            json.dumps(
                [url, kind, key if key is not None else evidence], ensure_ascii=False
            )
        )
        self.items[ident] = {
            "id": ident,
            "url": url,
            "type": kind,
            "priority": priority,
            "evidence": evidence,
            "cause": cause,
            "action": action,
            "status": "new",
            "first": self.now,
            "last": self.now,
        }

    def reconcile(self, previous, complete=True):
        for ident, old in previous.items():
            if ident in self.items:
                cur = self.items[ident]
                cur.update(
                    first=old["first"],
                    status="recurring" if old["status"] == "resolved" else "existing",
                )
            elif (
                old["url"] in self.data["http"]
                and self.data["http"][old["url"]]["result"]
                in ("blocked", "inconclusive")
                and old["status"] != "resolved"
            ):
                self.items[ident] = old
            elif complete:
                self.items[ident] = dict(old, status="resolved", last=self.now)

    def save(self, out, history=None, complete=True):
        out.mkdir(parents=True, exist_ok=True)
        if history and complete:
            history.parent.mkdir(parents=True, exist_ok=True)
            self.reconcile(json.loads(history.read_text()) if history.exists() else {})
            history.write_text(json.dumps(self.items, ensure_ascii=False))
        rows = sorted(
            self.items.values(),
            key=lambda x: (
                x["status"] == "resolved",
                x["priority"],
                x["type"],
                x["url"],
            ),
        )
        active = [r for r in rows if r["status"] != "resolved"]
        counts = Counter(x["priority"] for x in active)
        summary = " · ".join(f"P{i} {counts[f'P{i}']}" for i in range(4))
        self.data.update(
            counts={f"P{i}": counts[f"P{i}"] for i in range(4)}, issues=rows
        )
        (out / "audit.json").write_text(
            json.dumps(self.data, ensure_ascii=False, indent=1)
        )
        cols = (
            list(rows[0])
            if rows
            else [
                "id",
                "url",
                "type",
                "priority",
                "evidence",
                "cause",
                "action",
                "status",
                "first",
                "last",
            ]
        )
        with (out / "issues.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(cols)
            for r in rows:
                writer.writerow(
                    [
                        ("'" if r[k].lstrip().startswith(("=", "+", "-", "@")) else "")
                        + r[k]
                        for k in cols
                    ]
                )
        top = Counter(r["type"] for r in active)
        md = f"""# Motoopen · Maintenance V2.0 · audit only

{self.now} · {self.data["sha"]}

{len(self.data["pages"])} HTML · {len(self.data["http"])} HTTP probes · {len(self.data["browser"])} browser samples · {len(self.data["lighthouse"])} Lighthouse

**{summary}**

| Check | Open |
|---|---:|
""" + "".join(f"| {k} | {v} |\n" for k, v in top.most_common())
        md += "\nSee artifact dashboard, audit.json, issues.csv and available screenshots. Schema checks do not establish Google eligibility.\n"
        (out / "summary.md").write_text(md)
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
                f.write(md)
        esc = html.escape
        table = "".join(
            "<tr>" + "".join("<td>" + esc(row[k]) + "</td>" for k in cols) + "</tr>"
            for row in rows
        )
        (out / "index.html").write_text(
            """<!doctype html><meta charset=utf-8><title>Motoopen Maintenance</title>
<style>body{font:15px system-ui;margin:2rem;color:#10344a}th{background:#10344a;color:white;position:sticky;top:0}td,th{padding:.6rem;min-width:6rem;max-width:23rem;overflow-wrap:anywhere;vertical-align:top}tr:nth-child(even){background:#edf4f6}input{padding:.7rem;width:20rem}</style>
<h1>Motoopen · V2 audit</h1><h2>"""
            + summary
            + "</h2>"
            + esc(self.now)
            + (
                ' · <a href="trends.html">90-day trends</a>'
                if (out / "trends.html").exists()
                else ""
            )
            + """ · <a href="audit.json">JSON</a> · <a href="issues.csv">CSV</a>
<p><label>Filter <input type=search id=q></label><table><thead><tr>"""
            + "".join("<th>" + k + "</th>" for k in cols)
            + "</tr></thead><tbody>"
            + table
            + """</tbody></table>
<script>q.oninput=()=>document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q.value.toLowerCase()))</script>"""
        )
        print(md)
