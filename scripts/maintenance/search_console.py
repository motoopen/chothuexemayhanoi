"""Opt-in Search Console reader. Never upload query strings or account data."""

import json
import os
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote


def analyse(previous, current, queries):
    old = {r["keys"][0]: r for r in previous}
    now = {r["keys"][0]: r for r in current}
    drops = []
    for page, row in old.items():
        if row["impressions"] < 50 or page not in now:
            continue
        newer = now[page]
        if newer["position"] - row["position"] >= 3 or (
            row["clicks"] >= 10 and newer["clicks"] < row["clicks"] * 0.7
        ):
            drops.append(page)
    competing = defaultdict(set)
    for r in queries:
        if r["impressions"] >= 20:
            term, page = r["keys"]
            competing[term].add(page)
    return {
        "review": drops,
        "overlap": [sorted(p) for p in competing.values() if len(p) > 1],
    }


def collect(session, base, today):
    def post(endpoint, body):
        r = session.post(endpoint, json=body, timeout=25, allow_redirects=False)
        if r.status_code != 200:
            raise RuntimeError(f"Search Console HTTP {r.status_code}")
        return r.json()

    endpoint = (
        "https://www.googleapis.com/webmasters/v3/sites/"
        + quote(base, safe="")
        + "/searchAnalytics/query"
    )

    def rows(offset, dimensions):
        end = today - timedelta(days=3 + offset)
        return post(
            endpoint,
            {
                "startDate": str(end - timedelta(days=27)),
                "endDate": str(end),
                "dimensions": dimensions,
                "rowLimit": 25000,
                "dataState": "final",
            },
        ).get("rows", [])

    prior, current = rows(28, ["page"]), rows(0, ["page"])
    result = analyse(prior, current, rows(0, ["query", "page"]))
    result["metrics"] = [
        {k: r[k] for k in ("keys", "clicks", "impressions", "ctr", "position")}
        for r in current
    ]
    candidates = list(
        dict.fromkeys([base, *result["review"], *(r["keys"][0] for r in current)])
    )
    result["inspection"] = {}
    for url in [u for u in candidates if u.startswith(base)][:10]:
        data = post(
            "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
            {"inspectionUrl": url, "siteUrl": base},
        )
        status = data.get("inspectionResult", {}).get("indexStatusResult", {})
        result["inspection"][url] = status.get("verdict", "UNKNOWN")
    return result


def main():
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2.service_account import Credentials

    info = json.loads(os.environ.pop("GSC_SERVICE_ACCOUNT_JSON"))
    if info.get("token_uri") != "https://oauth2.googleapis.com/token":
        raise ValueError("Unexpected token endpoint")
    credentials = Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/webmasters.readonly"]
    )
    base = json.loads(Path("config/maintenance/_policy.json").read_text())["base"]
    data = collect(AuthorizedSession(credentials), base, datetime.now(UTC).date())
    target = Path(os.environ["GSC_OUT"])
    target.mkdir(parents=True, exist_ok=True)
    (target / "search-console.json").write_text(json.dumps(data, ensure_ascii=False))
    print("Search Console collection completed. Query strings excluded.")


if __name__ == "__main__":
    main()
