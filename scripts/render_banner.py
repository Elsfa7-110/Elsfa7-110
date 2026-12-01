#!/usr/bin/env python3
"""Generate the profile banner SVGs (light + dark) with a typewriter line.

The third prompt line types "ELSFA7-110", holds, deletes, and retypes — pure SMIL,
so it animates inside an <img> on GitHub.
"""
from __future__ import annotations

import os

PHOTO_PATH = "assets/photo-b64.txt"
TEXT = "ELSFA7-110"
CHAR_W = 9.0
X0 = 86.0
TYPE_STEP = 0.12
DEL_STEP = 0.075
HOLD_END = TYPE_STEP * len(TEXT) + 1.70      # typing done + hold
DEL_END = HOLD_END + DEL_STEP * len(TEXT)
DUR = 4.0

PALETTES = {
    "dark": {
        "shell1": "#0B1118", "shell2": "#0E1723", "chrome": "#080D13",
        "chrome_text": "#5C6B7A", "hair": "#16212D", "dots": "#22D3EE",
        "name": "#E6EDF3", "sub": "#7D8B9A", "divider": "#1C2836",
        "prompt": "#34D399", "cmd": "#C9D5E1", "arrow": "#4B5A69",
        "out": "#8B99A8", "tool": "#22D3EE", "sep": "#33414F",
        "typed": "#E6EDF3", "cursor": "#22D3EE",
        "a1": "#22D3EE", "a2": "#34D399", "aura": "#22D3EE", "aura_op": "0.16",
        "photo_op": "0.52", "photo_blur": "2.6", "photo_wash": "0.22",
    },
    "light": {
        "shell1": "#FFFFFF", "shell2": "#F4F7FA", "chrome": "#EDF1F5",
        "chrome_text": "#6E7A87", "hair": "#DCE3EA", "dots": "#0E7490",
        "name": "#0B0F14", "sub": "#5B6673", "divider": "#DCE3EA",
        "prompt": "#047857", "cmd": "#25303C", "arrow": "#9AA6B2",
        "out": "#5B6673", "tool": "#0E7490", "sep": "#C3CCD5",
        "typed": "#0B0F14", "cursor": "#0E7490",
        "a1": "#0E7490", "a2": "#047857", "aura": "#0E7490", "aura_op": "0.10",
        "photo_op": "0.42", "photo_blur": "2.6", "photo_wash": "0.68",
    },
}


def load_photo() -> str:
    try:
        with open(PHOTO_PATH) as fh:
            return fh.read().strip()
    except FileNotFoundError:
        return ""


def photo_layer(p: dict) -> str:
    b64 = load_photo()
    if not b64:
        return ""
    return (f'<image x="820" y="40" width="460" height="300" preserveAspectRatio="xMidYMid slice" '
            f'filter="url(#soft)" mask="url(#photoFade)" opacity="{p["photo_op"]}" '
            f'href="data:image/jpeg;base64,{b64}"/>'
            f'<rect x="820" y="40" width="460" height="300" fill="{p["shell2"]}" '
            f'opacity="{p["photo_wash"]}" mask="url(#photoFade)"/>')


def typing_chars(p: dict) -> str:
    out = []
    for i, ch in enumerate(TEXT):
        t_in = i * TYPE_STEP
        t_out = HOLD_END + (len(TEXT) - 1 - i) * DEL_STEP  # backspace from the right
        if i == 0:
            values, times = "1;1;0;0", f"0;{t_out / DUR:.4f};{t_out / DUR + 0.0008:.4f};1"
        else:
            values = "0;1;1;0;0"
            times = (f"0;{t_in / DUR:.4f};{t_out / DUR:.4f};"
                     f"{t_out / DUR + 0.0008:.4f};1")
        x = X0 + i * CHAR_W
        out.append(
            f'<text x="{x:.1f}" y="268" fill="{p["typed"]}" font-weight="600" opacity="1">{ch}'
            f'<animate attributeName="opacity" values="{values}" keyTimes="{times}" '
            f'calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"/></text>'
        )
    return "\n      ".join(out)


def cursor_anim() -> str:
    events = [(0.0, X0 + CHAR_W)]
    for i in range(len(TEXT)):
        events.append(((i + 1) * TYPE_STEP, X0 + (i + 1) * CHAR_W))
    for i in range(len(TEXT)):
        events.append((HOLD_END + i * DEL_STEP, X0 + (len(TEXT) - 1 - i) * CHAR_W))
    events.sort()
    events.append((DUR, events[-1][1]))
    times = ";".join(f"{t / DUR:.4f}" for t, _ in events)
    xs = ";".join(f"{x:.1f}" for _, x in events)
    return (f'<animate attributeName="x" values="{xs}" keyTimes="{times}" '
            f'calcMode="discrete" dur="{DUR}s" repeatCount="indefinite"/>')


def render(p: dict) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="340" viewBox="0 0 1280 340" role="img" aria-label="Ahmed Salah Abdalhfaz — Application Security Researcher">
  <defs>
    <linearGradient id="shell" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{p["shell1"]}"/>
      <stop offset="100%" stop-color="{p["shell2"]}"/>
    </linearGradient>
    <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p["a1"]}"/>
      <stop offset="100%" stop-color="{p["a2"]}"/>
    </linearGradient>
    <radialGradient id="aura" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="{p["aura"]}" stop-opacity="{p["aura_op"]}"/>
      <stop offset="100%" stop-color="{p["aura"]}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1.2" fill="{p["dots"]}" fill-opacity="0.10"/>
    </pattern>
    <filter id="soft" x="-15%" y="-15%" width="130%" height="130%">
      <feGaussianBlur stdDeviation="{p["photo_blur"]}"/>
    </filter>
    <linearGradient id="fadeGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000000"/>
      <stop offset="38%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="#FFFFFF"/>
    </linearGradient>
    <mask id="photoFade" maskUnits="userSpaceOnUse" x="820" y="40" width="460" height="300">
      <rect x="820" y="40" width="460" height="300" fill="url(#fadeGrad)"/>
    </mask>
    <clipPath id="win"><rect x="0" y="0" width="1280" height="340" rx="16"/></clipPath>
    <clipPath id="body"><rect x="0" y="40" width="1280" height="300"/></clipPath>
  </defs>

  <g clip-path="url(#win)">
    <rect width="1280" height="340" fill="url(#shell)"/>
    <rect x="0" y="40" width="1280" height="300" fill="url(#dots)" clip-path="url(#body)"/>
    <circle cx="1010" cy="200" r="300" fill="url(#aura)"/>

    <rect x="0" y="0" width="1280" height="40" fill="{p["chrome"]}"/>
    <circle cx="26" cy="20" r="6" fill="#FF5F57"/>
    <circle cx="48" cy="20" r="6" fill="#FEBC2E"/>
    <circle cx="70" cy="20" r="6" fill="#28C840"/>
    <text x="96" y="25" fill="{p["chrome_text"]}" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">elsfa7-110 — zsh — ~/whoami</text>
    <line x1="0" y1="40" x2="1280" y2="40" stroke="{p["hair"]}" stroke-width="1"/>

    {photo_layer(p)}

    <g font-family="'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif">
      <text x="64" y="118" fill="{p["name"]}" font-size="42" font-weight="700" letter-spacing="-0.6">Ahmed Salah Abdalhfaz</text>
      <text x="64" y="150" fill="{p["sub"]}" font-size="16">Application security researcher · penetration tester · Cairo, Egypt</text>
    </g>

    <line x1="64" y1="176" x2="520" y2="176" stroke="{p["divider"]}" stroke-width="1"/>

    <g font-family="ui-monospace, SFMono-Regular, 'JetBrains Mono', Menlo, Consolas, monospace" font-size="15">
      <text x="64" y="208" fill="{p["prompt"]}">$</text>
      <text x="86" y="208" fill="{p["cmd"]}">whoami</text>
      <text x="176" y="208" fill="{p["arrow"]}">→</text>
      <text x="200" y="208" fill="{p["out"]}">web &amp; API security · auth · recon · reporting</text>

      <text x="64" y="238" fill="{p["prompt"]}">$</text>
      <text x="86" y="238" fill="{p["cmd"]}">ls tools/</text>
      <text x="196" y="238" fill="{p["arrow"]}">→</text>
      <text x="220" y="238"><tspan fill="{p["tool"]}">nuclei-templates</tspan><tspan fill="{p["sep"]}">  ·  </tspan><tspan fill="{p["tool"]}">burp-extensions</tspan><tspan fill="{p["sep"]}">  ·  </tspan><tspan fill="{p["tool"]}">agent-skills</tspan></text>

      <text x="64" y="268" fill="{p["prompt"]}">$</text>
      {typing_chars(p)}
      <rect x="{X0 + CHAR_W * len(TEXT):.1f}" y="256" width="9" height="16" fill="{p["cursor"]}">
        {cursor_anim()}
      </rect>
    </g>

    <rect x="64" y="296" width="180" height="3" rx="1.5" fill="url(#bar)"/>
  </g>
</svg>
'''


def main() -> None:
    os.makedirs("assets", exist_ok=True)
    for theme, palette in PALETTES.items():
        path = f"assets/banner-{theme}.svg"
        with open(path, "w") as fh:
            fh.write(render(palette))
        print("wrote", path)


if __name__ == "__main__":
    main()
