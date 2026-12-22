#!/usr/bin/env python3
"""Render the hero banner as three stacked bands: a full-width top bar, a row of clickable tiles, and a
full-width hero with the light ribbons. Only the tile row is cut into columns. Then run:

  python3 scripts/banner.py        # writes assets/banner/*.svg and the banner block in README.md
"""
import os
import random
import re
import xml.dom.minidom
from html import escape

from panels import BG, CSS, GLYPHS, MUTED, RIBBON, ROOT, W, attr, dots, sync_readme, tile

OUT = os.path.join(ROOT, "assets", "banner")
# card height, and where the tile row and the hero band start. MID stays above 100: a band shorter than
# GitHub's 24px line height leaves a gap on phones.
H, MID, LOW = 500, 104, 244
REPOS = "https://github.com/tashobi02?tab=repositories"
INSTA = "https://instagram.com/tashobi_02"

# file, glyph, colour, caption, link, title
# The columns must be equally wide: unequal ones round to different heights and leave a 1px seam.
TILES = [
    ("profile", "net", 0, "tashobi02", "#about-me", "Profile: about me"),
    ("game-ai", "go", 4, "Game AI", "#research", "Game AI: research and highlights"),
    ("code", "code", 1, "Code", REPOS, "Code: all repositories"),
    ("arch", "arch", 5, "Arch", "https://archlinux.org", "Arch Linux, btw"),
    ("lifting", "lift", 2, "Lifting", INSTA, "Bodybuilding"),
    ("swimming", "swim", 3, "Swimming", INSTA, "Swimming"),
    ("driving", "wheel", 6, "Driving", INSTA, "Driving"),
    ("locked", "lock", 7, "Locked", "#about-me", "Classified project, reveal soon"),
]
PCT = 100 / len(TILES)
assert PCT == 12.5


def band(name, x, y, w, h, body, label, defs=""):
    """Crop one window out of the shared 1200x500 card, so gradients line up across files."""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h}" viewBox="{x:g} {y} {w:g} {h}" preserveAspectRatio="none" role="img" aria-label="{attr(label)}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">{BG}</linearGradient>
<radialGradient id="halo" cx=".78" cy=".72" r=".55"><stop offset="0" stop-color="#3b82f6" stop-opacity=".45"/><stop offset="1" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="20"/></clipPath>{defs}
<style>{CSS}</style>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#halo)"/>
{body}
</g></svg>'''
    path = os.path.join(OUT, f"{name}.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    xml.dom.minidom.parse(path)  # self-check: valid XML


def main():
    os.makedirs(OUT, exist_ok=True)
    rnd = random.Random(7)  # the dots() boxes keep clear of text, where a speck reads as punctuation

    tabs = "".join(f'<text x="{x}" y="64" style="font-size:21px;fill:{c};font-weight:{b}">{t}</text>'
                   for x, t, c, b in [(60, "Profile", "#fff", 600), (160, "Builds", MUTED, 400), (252, "Life", MUTED, 400)])
    band("top", 0, 0, W, MID, dots(rnd, 0, 0, W, 46, 9) + tabs + '''<rect x="60" y="74" width="66" height="3" rx="1.5" fill="#fff"/>
<g stroke="#c7d2fe" stroke-width="2.2" fill="none" stroke-linecap="round"><circle cx="1010" cy="56" r="8"/><path d="M1016 62L1022 68"/><circle cx="1062" cy="58" r="9" stroke-dasharray="3.2 2.4"/><circle cx="1062" cy="58" r="3.5"/></g>
<circle cx="1118" cy="58" r="17" fill="#1793d1"/><text x="1118" y="64" text-anchor="middle" style="font-size:17px;font-weight:700;fill:#fff">O</text>''',
         "Console home screen, Profile tab selected")

    w, cells = W // len(TILES), []
    for i, (name, glyph, k, caption, href, title) in enumerate(TILES):
        active = i == 0
        size = 84 if active else 72
        x = 60 + i * 144  # spreads the row from the left margin (60) to the right one (1140)
        assert i * w <= x and x + size <= (i + 1) * w, f"{name} tile leaves its column"
        ring = '<rect class="focus" x="56" y="112" width="92" height="92" rx="22" fill="none" stroke="#fff" stroke-width="3"/>' if active else ""
        band(name, i * w, MID, w, LOW - MID, dots(rnd, i * w, MID, (i + 1) * w, 208, 1) + f'''<g class="in" style="animation-delay:{i * .07:.2f}s">{ring}{tile(x, 158 - size // 2, size, glyph, k)}
<text x="{x + size // 2}" y="226" text-anchor="middle" style="font-size:15px;{'font-weight:600;fill:#fff' if active else f'fill:{MUTED}'}">{caption}</text></g>''', title)
        cells.append((name, PCT, href, title))

    ribbons = "".join(f'<path class="r" d="{d}" stroke="url(#rib)" stroke-width="{sw}" fill="none" style="animation-duration:{s}s"/>' for d, sw, s in [
        ("M-100 400 C 200 300, 450 470, 750 360 S 1150 260, 1300 330", 3, 14),
        ("M-100 440 C 250 360, 520 500, 820 410 S 1180 330, 1300 380", 2, 19),
        ("M-100 470 C 300 420, 600 520, 900 450 S 1200 400, 1300 430", 1.5, 16)])
    band("hero", 0, LOW, W, H - LOW, f'''<g filter="url(#soft)">{ribbons}</g>{dots(rnd, 600, LOW, W, H, 22)}
<text x="60" y="318" style="font-size:58px;font-weight:700;fill:#fff;letter-spacing:-1px">Hi, I'm Obidit Islam</text>
<text x="62" y="362" xml:space="preserve" style="font-size:21px;fill:#b9c6e4">Computer Science Senior  •  ML/AI Systems  •  Game AI</text>
<rect x="60" y="398" width="168" height="52" rx="26" fill="#fff"/><path d="M88 413L104 424L88 435Z" fill="#0b1020"/><text x="116" y="431" style="font-size:19px;font-weight:600;fill:#0b1020">Explore</text>
<circle cx="262" cy="424" r="26" fill="#fff" fill-opacity=".14" stroke="#fff" stroke-opacity=".25"/><g fill="#fff"><circle cx="252" cy="424" r="2.6"/><circle cx="262" cy="424" r="2.6"/><circle cx="272" cy="424" r="2.6"/></g>''',
         "Hi, I'm Obidit Islam. Computer Science Senior, ML/AI Systems, Game AI. Explore my research and highlights.",
         f'<linearGradient id="rib" x1="0" y1="0" x2="1" y2="0">{RIBBON.replace(".35", ".55")}</linearGradient>'
         '<filter id="soft" x="-10%" y="-50%" width="120%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>')

    # one line, no whitespace: any gap between the images would show as a seam
    cells = [("top", 100, "#about-me", "Profile: about me"), *cells, ("hero", 100, "#research", "Explore: research and highlights")]
    html = "".join(f'<a href="{href}" title="{escape(title)}"><img src="assets/banner/{n}.svg" width="{pct:g}%" align="top" alt="" /></a>' for n, pct, href, title in cells)
    path = os.path.join(ROOT, "README.md")
    with open(path, encoding="utf-8") as f:
        s = f.read()
    s, n = re.subn(r"(<!-- banner -->\n).*?(\n<!-- /banner -->)", lambda m: m[1] + f'<p align="center">{html}</p>' + m[2], s, flags=re.S)
    assert n == 1, f"README.md needs exactly one banner block, found {n}"
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)
    sync_readme()  # fills the alts


if __name__ == "__main__":
    main()
