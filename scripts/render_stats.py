#!/usr/bin/env python3
"""Render self-hosted GitHub activity cards (light + dark) for the profile README.

Data source: GitHub GraphQL API. Token from $GITHUB_TOKEN or the gh CLI.
Writes assets/stats-dark.svg and assets/stats-light.svg.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

OWNER = "Elsfa7-110"
PHOTO_PATH = "assets/stats-photo-b64.txt"
W, H = 1000, 360

PALETTES = {
    "dark": {
        "bg1": "#0A0E13", "bg2": "#0D1420", "border": "#1B2735",
        "text": "#E6EDF3", "muted": "#8B949E", "label": "#22D3EE",
        "track": "#141D29", "accent1": "#22D3EE", "accent2": "#34D399",
        "photo_op": "0.32", "photo_blur": "3", "wash": "0.60",
    },
    "light": {
        "bg1": "#FFFFFF", "bg2": "#F6F8FA", "border": "#D8E0E8",
        "text": "#0B0F14", "muted": "#57606A", "label": "#0E7490",
        "track": "#E6EBF0", "accent1": "#0E7490", "accent2": "#047857",
        "photo_op": "0.24", "photo_blur": "3.4", "wash": "0.80",
    },
}


def token() -> str:
    t = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if t:
        return t
    return subprocess.check_output(["gh", "auth", "token"], text=True).strip()


def gql(query: str) -> dict:
    env = dict(os.environ, GH_TOKEN=token())
    p = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                       capture_output=True, text=True, env=env)
    data = json.loads(p.stdout)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]


def load_photo() -> str:
    try:
        with open(PHOTO_PATH) as fh:
            return fh.read().strip()
    except FileNotFoundError:
        return ""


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
                isFork isArchived isPrivate stargazerCount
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
    ordered = sorted(langs.items(), key=lambda kv: -kv[1]["size"])
    top = [(n, v["size"] / total_bytes * 100, v["color"]) for n, v in ordered[:4]]
    rest = sum(v["size"] for _, v in ordered[4:]) / total_bytes * 100
    if rest > 0.4:
        top.append(("Other", rest, "#8B949E"))

    d = gql("""
    query {
      user(login: "%s") {
        followers { totalCount }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { contributionCount } }
          }
        }
      }
    }""" % OWNER)

    cal = d["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[day["contributionCount"] for day in w["contributionDays"]] for w in cal["weeks"]][-52:]

    return {
        "repos": len(repos),
        "stars": sum(r["stargazerCount"] for r in repos),
        "followers": d["user"]["followers"]["totalCount"],
        "contributions": cal["totalContributions"],
        "weeks": weeks,
        "langs": top,
    }


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def photo_layer(p: dict) -> str:
    b64 = load_photo()
    if not b64:
        return ""
    return (f'<image x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" '
            f'filter="url(#soft)" opacity="{p["photo_op"]}" href="data:image/jpeg;base64,{b64}"/>'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="{p["bg1"]}" opacity="{p["wash"]}"/>')


def render(stats: dict, p: dict) -> str:
    # --- contribution heatmap ----------------------------------------------
    weeks = stats["weeks"] or [[0] * 7]
    levels = [0.22, 0.42, 0.66, 1.0]
    cells = []
    for col, days in enumerate(weeks):
        for row, count in enumerate(days):
            x = 48 + col * 17
            y = 70 + row * 17
            if count == 0:
                cells.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{p["track"]}"/>')
                continue
            idx = 0 if count < 2 else 1 if count < 5 else 2 if count < 10 else 3
            cells.append(
                f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{p["accent1"]}" '
                f'fill-opacity="{levels[idx]}"/>'
            )
    bars = cells

    # --- key figures -------------------------------------------------------
    figures = [
        (f"{stats['contributions']}", "CONTRIBUTIONS"),
        (f"{stats['stars']}", "STARS EARNED"),
        (f"{stats['followers']}", "FOLLOWERS"),
        (f"{stats['repos']}", "PUBLIC REPOS"),
    ]
    cols = [48, 292, 536, 780]
    figures_svg = []
    for (value, label), x in zip(figures, cols):
        figures_svg.append(
            f'<text x="{x}" y="238" fill="{p["text"]}" font-size="32" font-weight="700">{esc(value)}</text>'
            f'<text x="{x}" y="258" fill="{p["muted"]}" font-size="10" letter-spacing="2.4">{label}</text>'
        )

    # --- language bar ------------------------------------------------------
    bar_x, bar_w = 48, 904
    seg, legend, cursor = [], [], bar_x
    for i, (name, pct, color) in enumerate(stats["langs"]):
        width = bar_w * pct / 100
        seg.append(f'<rect x="{cursor:.1f}" y="316" width="{max(1.5, width - 2):.1f}" height="12" rx="3" fill="{color}"/>')
        lx = bar_x + sum(bar_w * s[1] / 100 for s in stats["langs"][:i])
        legend.append(
            f'<circle cx="{lx + 5:.1f}" cy="349" r="4" fill="{color}"/>'
            f'<text x="{lx + 15:.1f}" y="353" fill="{p["muted"]}" font-size="11">{esc(name)} '
            f'<tspan fill="{p["text"]}">{pct:.0f}%</tspan></text>'
        )
        cursor += width

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub activity for {OWNER}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{p["bg1"]}"/><stop offset="100%" stop-color="{p["bg2"]}"/>
    </linearGradient>
    <linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p["accent1"]}"/>
      <stop offset="60%" stop-color="{p["accent2"]}" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="{p["accent2"]}" stop-opacity="0"/>
    </linearGradient>
    <filter id="soft" x="-10%" y="-10%" width="120%" height="120%">
      <feGaussianBlur stdDeviation="{p["photo_blur"]}"/>
      <feColorMatrix type="saturate" values="0.35"/>
    </filter>
    <clipPath id="card"><rect width="{W}" height="{H}" rx="16"/></clipPath>
  </defs>
  <g clip-path="url(#card)" font-family="'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    {photo_layer(p)}
    <rect x="0" y="0" width="{W}" height="{H}" fill="none" stroke="{p["border"]}" stroke-width="1.5"/>

    <text x="48" y="46" fill="{p["label"]}" font-size="11" font-weight="600" letter-spacing="4">ACTIVITY · LAST 12 MONTHS</text>
    <text x="952" y="46" fill="{p["muted"]}" font-size="12" text-anchor="end">daily grid · 52 weeks</text>
    <rect x="48" y="60" width="120" height="2.5" rx="1.25" fill="url(#rule)"/>

    {"".join(bars)}
    <line x1="48" y1="204" x2="952" y2="204" stroke="{p["border"]}" stroke-width="1"/>

    {"".join(figures_svg)}
    <line x1="48" y1="276" x2="952" y2="276" stroke="{p["border"]}" stroke-width="1"/>

    <text x="48" y="300" fill="{p["muted"]}" font-size="10" letter-spacing="2.4">LANGUAGE FOOTPRINT</text>
    {"".join(seg)}
    {"".join(legend)}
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
    print(json.dumps({k: v for k, v in stats.items() if k not in ("langs", "weeks")}))
    print("weeks peak:", max(stats["weeks"]), "bars:", len(stats["weeks"]))
    print("langs:", [(n, round(pct, 1)) for n, pct, _ in stats["langs"]])


if __name__ == "__main__":
    main()
