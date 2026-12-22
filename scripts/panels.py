#!/usr/bin/env python3
"""Render the README panels and assets/neofetch.svg in the same console-home style as the banner,
then copy their text into README.md (the <details> blocks and every local image's alt).
Edit the content below, then run:

  python3 scripts/panels.py        # needs network for skillicons
"""
import os
import random
import re
import urllib.request
from xml.sax.saxutils import escape

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "assets", "panels")
W = 1200
FONT = "'Segoe UI', 'SF Pro Display', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
TXT, MUTED, BOLD, ACCENT = "#c9d5ee", "#9fb3d9", "#ffffff", "#38bdf8"
BG = '<stop offset="0" stop-color="#040b1f"/><stop offset=".6" stop-color="#081a45"/><stop offset="1" stop-color="#0a2d6e"/>'
RIBBON = '<stop offset="0" stop-color="#93c5fd" stop-opacity="0"/><stop offset=".5" stop-color="#bfdbfe" stop-opacity=".35"/><stop offset="1" stop-color="#93c5fd" stop-opacity="0"/>'
# entrances use fill-mode "backwards", so renderers without CSS animation still show the final state
CSS = f"""text{{font-family:{FONT}}}.d{{animation:drift ease-in-out infinite alternate}}.r{{animation:sway 16s ease-in-out infinite alternate}}
.in{{animation:rise .6s cubic-bezier(.16,1,.3,1) backwards}}.focus{{animation:focus 2.6s ease-in-out infinite}}.cursor{{animation:blink 1s steps(1) infinite}}
@keyframes drift{{from{{transform:translate(0,0)}}to{{transform:translate(var(--dx),-14px)}}}}@keyframes sway{{from{{transform:translateX(-50px)}}to{{transform:translateX(50px)}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}}}@keyframes focus{{50%{{stroke-opacity:.55}}}}@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.d,.r,.in,.focus,.cursor{{animation:none}}}}"""

# ---------- content (text in **bold** segments is highlighted) ----------
ABOUT = [
    ("cap", "**Computer Science Senior** pursuing a B.Sc. in CSE at **Islamic University of Technology (IUT)**, Dhaka", "Class of 2027"),
    ("work", "Completed **Industrial Training on Applied AI** at **Battery Low Interactive**", "Sep – Oct 2026"),
    ("lock", "Currently building **something I can't show yet**. It's still compiling in the dark, and the reveal is coming soon.", None),
    ("mail", "Reach me at **obiditbd@gmail.com**", None),
]
RESEARCH = [
    ("pad", "Affective Game Computing", "Adaptive NPC behaviour, player modelling, and emotion-driven game AI (SSL, IUT)"),
    ("rot", "Continual Model Editing & Unlearning", "Sequential LLM editing via null-space–projected Cayley rotations that preserve weight geometry"),
    ("chat", "Bengali NLP", "Hallucination detection and safety evaluation in Bengali LLMs"),
]
ACHIEVEMENTS = [  # tile, result, event, detail
    ("Top 20", "Finalist (Top 20 / 400+)", "IUT Agentic AI Hackathon", "Built AgriSense AI"),
    ("4th", "4th Place (50+ teams)", "HerWILL × UAP Safe Social Media Datathon 2026", "Macro F1 = 0.748"),
    ("9th", "9th Place", "Bengali LLM Hallucination-Detection Datathon", "Team Lead, F1 = 0.910"),
]
STACK = [  # group, {skillicons id: name}; 21 icons fill a 7 x 3 grid
    ("Languages", {"cpp": "C++", "c": "C", "py": "Python", "java": "Java", "ts": "TypeScript", "js": "JavaScript"}),
    ("Web", {"html": "HTML", "css": "CSS", "react": "React", "nextjs": "Next.js", "vite": "Vite", "tailwind": "Tailwind"}),
    ("ML & Data", {"pytorch": "PyTorch", "supabase": "Supabase", "postgres": "PostgreSQL"}),
    ("Tooling", {"docker": "Docker", "git": "Git", "linux": "Linux", "arch": "Arch Linux", "latex": "LaTeX", "vscode": "VS Code"}),
]
NEOFETCH = [
    ("OS", "Arch Linux x86_64"),
    ("Shell", "zsh"),
    ("Focus", "Affective game AI, LLM model editing"),
    ("Stack", "C++, Python, TypeScript, PyTorch"),
    ("Hobbies", "Bodybuilding, swimming, driving"),
    ("Playing", "Soulsborne games"),
    ("Name", "one of the rarest in the world"),
]
LOGO = r"""
                   -`
                  .o+`
                 `ooo/
                `+oooo:
               `+oooooo:
               -+oooooo+:
             `/:-:++oooo+:
            `/++++/+++++++:
           `/++++++++++++++:
          `/+++ooooooooooooo/`
         ./ooosssso++osssssso+`
        .oossssso-````/ossssss+`
       -osssssso.      :ssssssso.
      :osssssss/        osssso+++.
     /ossssssss/        +ssssooo/-
   `/ossssso+/:-        -:/+osssso+-
  `+sso+:-`                 `.-/+oso:
 `++:.                           `-/+/
 .`                                 `/
""".strip("\n").split("\n")

# ---------- icon glyphs, drawn in a 0..84 box ----------
ST = 'stroke="#e6f0ff" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"'
GLYPHS = {
    "cap":  f'<g {ST}><path d="M10 34L42 20L74 34L42 48Z"/><path d="M24 41V56C32 64 52 64 60 56V41M74 34V52"/></g>',
    "work": f'<g {ST}><rect x="16" y="28" width="52" height="38" rx="5"/><path d="M32 28V20H52V28M16 44H68"/></g>',
    "lift": f'<g {ST}><path d="M26 42H58"/><rect x="16" y="30" width="8" height="24" rx="2"/><rect x="60" y="30" width="8" height="24" rx="2"/><path d="M10 36V48M74 36V48"/></g>',
    "swim": f'<g {ST}><path d="M12 40C20 34 27 34 34 40S48 46 56 40 66 34 72 40M12 54C20 48 27 48 34 54S48 60 56 54 66 48 72 54"/></g><circle cx="58" cy="24" r="6" fill="#e6f0ff"/>',
    "pad":  f'<g {ST}><path d="M24 30H60C68 30 72 40 74 52C76 62 68 66 62 58L56 50H28L22 58C16 66 8 62 10 52C12 40 16 30 24 30Z"/><path d="M26 40V48M22 44H30"/></g><circle cx="56" cy="40" r="3" fill="#e6f0ff"/><circle cx="62" cy="46" r="3" fill="#e6f0ff"/>',
    "lock": f'<g {ST}><rect x="24" y="38" width="36" height="28" rx="6"/><path d="M31 38V29C31 16 53 16 53 29V38"/></g><circle cx="42" cy="51" r="4" fill="#e6f0ff"/>',
    "mail": f'<g {ST}><rect x="14" y="22" width="56" height="40" rx="6"/><path d="M16 26L42 46L68 26"/></g>',
    "bolt": '<path d="M46 10L20 48H40L36 74L64 34H44Z" fill="#e6f0ff"/>',
    "code": f'<path {ST} d="M24 30L38 42L24 54M44 56H62"/>',
    "arch": f'<path {ST} d="M42 18L66 66C58 60 50 57 42 57C34 57 26 60 18 66Z"/>',
    "wheel": f'<g {ST}><circle cx="42" cy="42" r="22"/><circle cx="42" cy="42" r="5"/><path d="M20 40H37M47 40H64M42 47V64"/></g>',
    "go":   '<path d="M18 22H66M18 42H66M18 62H66M22 18V66M42 18V66M62 18V66" stroke="#e6f0ff" stroke-opacity=".5" stroke-width="1.5"/>'
            '<circle cx="42" cy="42" r="8" fill="#0b1020" stroke="#e6f0ff" stroke-width="1.5"/><circle cx="62" cy="42" r="8" fill="#f4f7ff"/><circle cx="42" cy="22" r="8" fill="#f4f7ff"/>',
    "net":  '<g stroke="#e6f0ff" stroke-width="3" fill="none"><path d="M20 24L42 42L64 24M20 60L42 42L64 60M20 24L20 60M64 24L64 60"/></g>'
            '<g fill="#e6f0ff"><circle cx="20" cy="24" r="6"/><circle cx="20" cy="60" r="6"/><circle cx="42" cy="42" r="7"/><circle cx="64" cy="24" r="6"/><circle cx="64" cy="60" r="6"/></g>',
    "rot":  f'<g {ST}><path d="M62 30A24 24 0 1 0 66 50"/><path d="M62 16V30H48"/><rect x="34" y="34" width="16" height="16" rx="2"/></g>',
    "chat": f'<g {ST}><path d="M14 22H70V54H40L26 66V54H14Z"/><path d="M26 34H58M26 43H48"/></g>',
}
TILE_BG = [("#1e3a8a", "#0e7490"), ("#0f766e", "#134e4a"), ("#3730a3", "#1e1b4b"), ("#0369a1", "#082f49"),
           ("#334155", "#0f172a"), ("#1793d1", "#0b3a66"), ("#475569", "#1e293b"), ("#111827", "#030712")]


def text_w(s, size, bold=False):
    # ponytail: Arial-like width classes, not real metrics; viewers' fonts differ by a few percent
    em = sum(.3 if c in "iIjltfr.,:;'|!()[]/- " else .86 if c in "mwMW@%×" else .69 if c.isupper() else .55 for c in s)
    return em * size * (1.07 if bold else 1)


def fill(words, size, max_w):
    lines, cur, cur_w = [], [], 0.0
    for w, b in words:
        ww = text_w(w + " ", size, b)
        if cur and cur_w + ww > max_w and w[0] not in ",.;:)":
            lines.append(cur)
            cur, cur_w = [], 0.0
        cur.append((w, b))
        cur_w += ww
    return lines + [cur]


def wrap(rich, size, max_w):
    """Split '**bold** text' into balanced lines of (word, bold) runs that fit max_w."""
    words = [(w, i % 2 == 1) for i, part in enumerate(rich.split("**")) for w in part.split()]
    lines = fill(words, size, max_w)
    # tighten while the line count holds, so the last line is never a two-word orphan
    while len(lines) > 1 and max_w > 100 and len(tighter := fill(words, size, max_w - 10)) == len(lines):
        lines, max_w = tighter, max_w - 10
    return lines


def line_svg(x, y, runs, size, color=TXT):
    spans = []  # [text, bold], one per stretch of equal weight
    for i, (w, b) in enumerate(runs):
        text = w if i == 0 or w[0] in ",.;:)" else " " + w  # no space before punctuation that follows a bold run
        if spans and spans[-1][1] == b:
            spans[-1][0] += text
        else:
            spans.append([text, b])
    bold = ' font-weight="600"'
    body = "".join(f'<tspan fill="{BOLD if b else color}"{bold if b else ""}>{escape(t)}</tspan>' for t, b in spans)
    return f'<text x="{x}" y="{y}" xml:space="preserve" style="font-size:{size}px">{body}</text>'


def tile(x, y, size, glyph, k, label=None):
    a, b = TILE_BG[k % len(TILE_BG)]
    gid = f"g{x}_{y}_{k}"
    inner = (f'<g transform="scale({size / 84:.3f})">{GLYPHS[glyph]}</g>' if glyph else
             f'<text x="{size / 2}" y="{size / 2 + 6}" text-anchor="middle" style="font-size:{size * .3:.0f}px;font-weight:700;fill:#fff">{escape(label or "")}</text>')
    return (f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
            f'<g transform="translate({x} {y})"><rect width="{size}" height="{size}" rx="{size * .22:.0f}" fill="url(#{gid})"/>'
            f'<rect width="{size}" height="{size}" rx="{size * .22:.0f}" fill="none" stroke="#fff" stroke-opacity=".1"/>{inner}</g>')


def glass(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#ffffff" fill-opacity=".05" stroke="#ffffff" stroke-opacity=".12"/>'


def dots(rnd, x0, y0, x1, y1, n):
    """Drifting particles whose whole path stays inside the box, so image edges never cut one."""
    return "".join(
        f'<circle class="d" cx="{rnd.uniform(x0 + 23, x1 - 23):.0f}" cy="{rnd.uniform(y0 + 17, y1 - 3):.0f}" r="{rnd.choice([.8, 1.1, 1.5, 2])}" fill="#dbeafe" '
        f'style="--dx:{rnd.uniform(-20, 20):.0f}px;animation-duration:{rnd.uniform(6, 11):.1f}s;animation-delay:-{rnd.uniform(0, 9):.1f}s;opacity:{rnd.uniform(.2, .6):.2f}"/>'
        for _ in range(n))


def attr(s):
    return escape(s, {'"': "&quot;"})


def shell(path, h, body, label, seed, stars=True):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}" role="img" aria-label="{attr(label)}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">{BG}</linearGradient>
<radialGradient id="halo" cx=".85" cy=".1" r=".7"><stop offset="0" stop-color="#3b82f6" stop-opacity=".28"/><stop offset="1" stop-color="#3b82f6" stop-opacity="0"/></radialGradient>
<linearGradient id="rib" x1="0" y1="0" x2="1" y2="0">{RIBBON}</linearGradient>
<clipPath id="card"><rect width="{W}" height="{h}" rx="20"/></clipPath>
<filter id="soft" x="-10%" y="-50%" width="120%" height="200%"><feGaussianBlur stdDeviation="5"/></filter>
<style>{CSS}</style>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{h}" fill="url(#bg)"/><rect width="{W}" height="{h}" fill="url(#halo)"/>
<g filter="url(#soft)"><path class="r" d="M-100 {h - 30} C 250 {h - 90}, 550 {h + 10}, 850 {h - 50} S 1180 {h - 80}, 1300 {h - 40}" stroke="url(#rib)" stroke-width="3" fill="none"/></g>
{dots(random.Random(seed), 0, 0, W, h, h // 14 if stars else 0)}
{body}
</g></svg>'''
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)


def frame(name, h, body, label, seed, accent=""):
    title = (f'<text x="56" y="72" style="font-size:30px;font-weight:600;fill:#fff">{escape(name)}</text>'
             f'<rect x="56" y="86" width="{text_w(name, 30, True) * .95:.0f}" height="3" rx="1.5" fill="#fff"/>')
    if accent:
        title += (f'<text x="1144" y="72" text-anchor="end" xml:space="preserve" style="font-size:19px;fill:{MUTED}">'
                  f'<tspan fill="{ACCENT}">●</tspan>  {escape(accent)}</text>')
    shell(os.path.join(OUT, f"{name.split()[0].lower()}.svg"), h, title + "\n" + body, label, seed)


def about():
    parts, y, size = [], 124, 19
    for k, (glyph, rich, chip) in enumerate(ABOUT):
        chip_w = round(text_w(chip, 15)) + 28 if chip else 0
        lines = wrap(rich, size, 1144 - 124 - (chip_w + 24 if chip else 0))
        parts.append(tile(56, y, 48, glyph, k))
        ty = y + 24 + 7 - (len(lines) - 1) * 13
        parts += [line_svg(124, ty + i * 26, ln, size) for i, ln in enumerate(lines)]
        if chip:
            parts.append(f'<rect x="{1144 - chip_w}" y="{y + 10}" width="{chip_w}" height="28" rx="14" fill="#fff" fill-opacity=".1" stroke="#fff" stroke-opacity=".18"/>'
                         f'<text x="{1144 - chip_w / 2}" y="{y + 29}" text-anchor="middle" style="font-size:15px;fill:#e6f0ff">{escape(chip)}</text>')
        y += 68
    label = "About Me. " + " ".join(r.replace("**", "").rstrip(".") + (f" ({c})." if c else ".") for _, r, c in ABOUT)
    frame("About Me", y + 20, "".join(parts), label, 1)


def card(x, title, glyph, items, numbered):
    parts, w = [], 536
    parts.append(tile(x + 24, 140, 40, glyph, 0 if numbered else 2))
    parts.append(f'<text x="{x + 78}" y="{167}" style="font-size:22px;font-weight:600;fill:#fff">{escape(title)}</text>')
    y = 208
    for k, (icon, head, *descs) in enumerate(items):
        parts.append(tile(x + 24, y, 44, None if numbered else icon, k + 1, icon if numbered else None))
        heads = wrap(f"**{head}**", 18, w - 110)
        ty = y + 18
        for ln in heads:
            parts.append(line_svg(x + 84, ty, ln, 18)); ty += 24
        for ln in (ln for d in descs for ln in wrap(d, 16, w - 110)):
            parts.append(line_svg(x + 84, ty, ln, 16, MUTED)); ty += 22
        y = max(ty, y + 44) + 18
    return parts, y


def research():
    left, ly = card(56, "Research Interests", "net", RESEARCH, False)
    right, ry = card(608, "Achievements", "bolt", ACHIEVEMENTS, True)
    h = max(ly, ry) + 20
    body = glass(56, 120, 536, h - 140) + glass(608, 120, 536, h - 140) + "".join(left + right)
    label = ("Research and Highlights. Research interests: " + "; ".join(f"{a}: {b}" for _, a, b in RESEARCH)
             + ". Achievements: " + "; ".join(", ".join(a[1:]) for a in ACHIEVEMENTS) + ".")
    frame("Research & Highlights", h + 20, body, label, 2)


def stack():
    ids = ",".join(i for _, group in STACK for i in group)
    req = urllib.request.Request(f"https://skillicons.dev/icons?i={ids}&perline=7&theme=dark", headers={"User-Agent": "readme-panels"})
    icons = urllib.request.urlopen(req, timeout=30).read().decode()
    m = re.search(r'viewBox="([^"]+)"', icons)
    assert m, "skillicons response has no viewBox"
    vb = m.group(1)
    _, _, vw, vh = map(float, vb.split())
    inner = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", icons.strip())
    iw = 720
    ih = round(iw * vh / vw)
    body = f'<svg x="{(W - iw) // 2}" y="122" width="{iw}" height="{ih}" viewBox="{vb}">{inner}</svg>'
    frame("Tech Stack", 122 + ih + 44, body, "Tech Stack. " + " ".join(f"{g}: {', '.join(n.values())}." for g, n in STACK), 3)


def headers():
    frame("GitHub Analytics", 118, "", "GitHub Analytics for @tashobi02", 4, "@tashobi02 • live metrics")


def neofetch():
    def text(x, y, spans, delay, size=20):
        body = "".join("<tspan" + (f' x="{sx}"' if sx else "") + f' fill="{c}"' + (' font-weight="700"' if b else "") + f">{escape(t)}</tspan>" for t, c, b, sx in spans)
        return f'<text class="in" x="{x}" y="{y:g}" xml:space="preserve" style="font-family:{MONO};font-size:{size}px;animation-delay:{delay:.2f}s">{body}</text>'

    prompt = [("[", MUTED, 0, 0), ("obidit@archlinux", ACCENT, 1, 0), (" ~", TXT, 0, 0), ("]$", MUTED, 0, 0)]
    x, vx = 540, 660
    parts = [f'<rect x=".75" y=".75" width="{W - 1.5}" height="506.5" rx="19.25" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="1.5"/>',
             f'<rect width="{W}" height="60" fill="#fff" fill-opacity=".05"/><path d="M0 60H{W}" stroke="#fff" stroke-opacity=".12" stroke-width="1.5"/>',
             '<circle cx="36" cy="30" r="8" fill="#f87171"/><circle cx="62" cy="30" r="8" fill="#fbbf24"/><circle cx="88" cy="30" r="8" fill="#4ade80"/>',
             f'<text x="600" y="36" text-anchor="middle" style="font-family:{MONO};font-size:17px;fill:{MUTED}">obidit@archlinux: ~ (zsh)</text>']
    parts += [text(70, 112 + i * 19.5, [(ln, ACCENT, 1, 0)], i * .04, 17) for i, ln in enumerate(LOGO)]
    parts += [text(x, 112, prompt + [(" neofetch", TXT, 0, 0)], .05),
              text(x, 156, [("obidit", ACCENT, 1, 0), ("@", MUTED, 0, 0), ("archlinux", ACCENT, 1, 0)], .8, 25),
              f'<rect class="in" x="{x}" y="170" width="240" height="3" rx="1.5" fill="{ACCENT}" style="animation-delay:.85s"/>']
    parts += [text(x, 208 + i * 31, [(k, ACCENT, 1, 0), (v, TXT, 0, vx)], .9 + i * .12) for i, (k, v) in enumerate(NEOFETCH)]
    ramp = ["#1e3a8a", "#1d4ed8", "#0369a1", "#1793d1", "#38bdf8", "#7dd3fc", "#bfdbfe", "#ffffff"]
    parts.append('<g class="in" style="animation-delay:1.8s">' + "".join(f'<rect x="{x + i * 36}" y="418" width="36" height="18" fill="{c}"/>' for i, c in enumerate(ramp)) + "</g>")
    parts.append(text(x, 474, prompt + [(" # I use Arch, btw ", "#7dd3fc", 0, 0)], 2)[:-7] + f'<tspan class="cursor" fill="{TXT}">█</tspan></text>')
    label = "neofetch on Arch Linux, obidit@archlinux. " + " ".join(f"{k}: {v}." for k, v in NEOFETCH) + " I use Arch, btw."
    shell(os.path.join(ROOT, "assets", "neofetch.svg"), 508, "\n".join(parts), label, 6, stars=False)  # specks between monospace glyphs read as punctuation


# ---------- README text, generated from the same content ----------
def table(head, rows):
    return "\n".join(f"| {' | '.join(r)} |" for r in [head, [":---"] * len(head), *rows])


def details(title, body):
    return f"<details>\n<summary><b>{escape(title)}, as text</b></summary>\n\n{body}\n\n</details>"


def sync_readme():
    """Rewrite the <!-- panels:x --> blocks, and set every local SVG's alt to that SVG's aria-label."""
    mail = "**obiditbd@gmail.com**"
    blocks = {
        "about": details("About Me", "\n".join(
            f"- {r.replace(mail, '**[obiditbd@gmail.com](mailto:obiditbd@gmail.com)**')}" + (f" (`{c}`)" if c else "") for _, r, c in ABOUT)),
        "research": details("Research & Highlights",
            "#### Research Interests\n\n" + table(["Area", "Focus"], [[f"**{a}**", b] for _, a, b in RESEARCH])
            + "\n\n#### Achievements\n\n" + table(["Result", "Event", "Details"], [[f"**{r}**", e, d] for _, r, e, d in ACHIEVEMENTS])),
        "tech": details("Tech Stack", table(["Group", "Tools"], [[f"**{g}**", ", ".join(n.values())] for g, n in STACK])),
    }
    path = os.path.join(ROOT, "README.md")
    with open(path, encoding="utf-8") as f:
        s = f.read()
    for key, block in blocks.items():
        s, n = re.subn(rf"(<!-- panels:{key} -->\n).*?(\n<!-- /panels:{key} -->)", lambda m: m[1] + "\n" + block + "\n" + m[2], s, flags=re.S)
        assert n == 1, f"README.md needs exactly one panels:{key} block, found {n}"

    def alt(m):
        with open(os.path.join(ROOT, m[2]), encoding="utf-8") as f:
            return m[1] + re.search(r'aria-label="([^"]*)"', f.read())[1] + '"'

    s = re.sub(r'(<img src="(assets/[^"]+\.svg)"[^>]*? alt=")[^"]*"', alt, s)
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)


if __name__ == "__main__":
    for f in (about, research, stack, headers, neofetch):
        f()
    for name in os.listdir(OUT):  # self-check: every panel is valid XML
        __import__("xml.dom.minidom").dom.minidom.parse(os.path.join(OUT, name))
    __import__("xml.dom.minidom").dom.minidom.parse(os.path.join(ROOT, "assets", "neofetch.svg"))
    sync_readme()
    print("panels ->", sorted(os.listdir(OUT)))
