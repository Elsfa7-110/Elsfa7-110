#!/usr/bin/env python3
"""Render self-hosted GitHub stats cards (light + dark) for the profile README.

Data source: GitHub GraphQL API. Token from $GITHUB_TOKEN or the gh CLI.
Writes assets/stats-dark.svg and assets/stats-light.svg.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

OWNER = "Elsfa7-110"
W, H = 1000, 340

PALETTES = {
    "dark": {
        "bg1": "#0A0E13", "bg2": "#0D1420", "border": "#1B2735",
        "text": "#E6EDF3", "muted": "#8B949E", "label": "#22D3EE",
        "track": "#141D29", "accent1": "#22D3EE", "accent2": "#34D399",
    },
    "light": {
        "bg1": "#FFFFFF", "bg2": "#F6F8FA", "border": "#D8E0E8",
        "text": "#0B0F14", "muted": "#57606A", "label": "#0E7490",
        "track": "#E6EBF0", "accent1": "#0E7490", "accent2": "#047857",
    },
}


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def gql(query: str, **variables) -> dict:
    cmd = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        cmd += ["-f", f"{k}={v}"]
    env = dict(os.environ, GH_TOKEN=token())
    p = subprocess.run(cmd, capture_output=True, text=True, env=env)
    data = json.loads(p.stdout)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]


def collect() -> dict:
    repos, cursor = [], None
    while True:
        after = f', after: "{cursor}"' if cursor else ""
        d = gql(f"""
        query {{
          repositoryOwner(login: "{OWNER}") {{
            repositories(first: 100, ownerAffiliations: OWNER{after}) {{
              pageInfo {{ hasNextPage endCursor }}
              nodes {{
                name isFork isArchived isPrivate stargazerCount
                languages(first: 8, orderBy: {{field: SIZE, direction: DESC}}) {{
                  edges {{ size node {{ name color }} }}
                }}
              }}
            }}
          }}
        }}""")
        conn = d["repositoryOwner"]["repositories"]
        repos += [r for r in conn["nodes"]
                  if not r["isFork"] and not r["isArchived"] and not r["isPrivate"]]
        if not conn["pageInfo"]["hasNextPage"]:
            break
        cursor = conn["pageInfo"]["endCursor"]

    langs: dict[str, dict] = {}
    for r in repos:
        for e in (r.get("languages") or {}).get("edges", []):
            name = e["node"]["name"]
            entry = langs.setdefault(name, {"size": 0, "color": e["node"]["color"] or "#8B949E"})
            entry["size"] += e["size"]

    total_bytes = sum(v["size"] for v in langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1]["size"])[:4]

    d = gql("""
    query {
      user(login: "%s") {
        followers { totalCount }
        contributionsCollection { contributionCalendar { totalContributions } }
      }
    }""" % OWNER)

    return {
        "repos": len(repos),
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": d["user"]["followers"]["totalCount"],
        "contributions": d["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "langs": [(n, v["size"] / total_bytes * 100, v["color"]) for n, v in top],
    }


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(stats: dict, p: dict) -> str:
    metrics = [
        (f"{stats['repos']}", "PUBLIC REPOSITORIES"),
        (f"{stats['stars']}", "STARS EARNED"),
        (f"{stats['followers']}", "FOLLOWERS"),
        (f"{stats['contributions']}", "CONTRIBUTIONS / 12M"),
    ]
    cols = [48, 292, 536, 780]

    metric_svg = []
    for (value, label), x in zip(metrics, cols):
        metric_svg.append(
            f'<text x="{x}" y="112" fill="{p["text"]}" font-size="38" font-weight="700">{esc(value)}</text>'
            f'<text x="{x}" y="138" fill="{p["muted"]}" font-size="11" letter-spacing="2.2">{label}</text>'
        )

    rows = []
    track_x, track_w = 214, 690
    for i, (name, pct, color) in enumerate(stats["langs"]):
        y = 208 + i * 34
        w = max(6, round(track_w * pct / 100))
        rows.append(
            f'<text x="48" y="{y + 8}" fill="{p["text"]}" font-size="13">{esc(name)}</text>'
            f'<rect x="{track_x}" y="{y}" width="{track_w}" height="9" rx="4.5" fill="{p["track"]}"/>'
            f'<rect x="{track_x}" y="{y}" width="{w}" height="9" rx="4.5" fill="{color}"/>'
            f'<text x="952" y="{y + 9}" fill="{p["muted"]}" font-size="12" text-anchor="end">{pct:.1f}%</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats for {OWNER}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{p["bg1"]}"/><stop offset="100%" stop-color="{p["bg2"]}"/>
    </linearGradient>
    <linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p["accent1"]}"/><stop offset="100%" stop-color="{p["accent1"]}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
  </defs>
  <g clip-path="url(#card)" font-family="'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="none" stroke="{p["border"]}" stroke-width="1.5"/>
    <text x="48" y="46" fill="{p["label"]}" font-size="11" font-weight="600" letter-spacing="4">BY THE NUMBERS</text>
    <rect x="48" y="60" width="110" height="2.5" rx="1.25" fill="url(#rule)"/>
    {"".join(metric_svg)}
    <line x1="48" y1="166" x2="952" y2="166" stroke="{p["border"]}" stroke-width="1"/>
    <text x="48" y="188" fill="{p["muted"]}" font-size="11" letter-spacing="2.2">LANGUAGE FOOTPRINT</text>
    {"".join(rows)}
  </g>
</svg>
'''


def main() -> None:
    stats = collect()
    os.makedirs("assets", exist_ok=True)
    for theme, palette in PALETTES.items():
        path = f"assets/stats-{theme}.svg"
        with open(path, "w") as fh:
            fh.write(render(stats, palette))
        print("wrote", path)
    print(json.dumps({k: v for k, v in stats.items() if k != "langs"}))
    print("langs:", [(n, round(pct, 1)) for n, pct, _ in stats["langs"]])


if __name__ == "__main__":
    main()
