#!/usr/bin/env python3
"""Render an animated snake that eats the GitHub contribution grid and grows as it eats,
framed in the same console card as the README panels.

Usage:
  python scripts/snake.py <user> <out_dir> [calendar.json]

Without calendar.json the calendar is fetched from the GitHub GraphQL API using $GITHUB_TOKEN.
Writes <out_dir>/github-snake-dark.svg and <out_dir>/github-snake.svg. No dependencies.
"""
import bisect
import heapq
import json
import math
import os
import sys
import urllib.request

from panels import BG, FONT, W

CELL, GAP = 11, 2
STEP = CELL + GAP
DT = 0.075            # seconds per grid step
BASE_LEN = 4          # starting length in cells
MAX_LEN = 45          # final length after eating everything
SUB = 4               # body segments per cell; fewer leaves the outline visibly beaded
ENTRY = BASE_LEN + 2  # head starts this many cells left of the grid, outside the card
R, TIP = 5.2, 2.0     # body and tail-tip radius; R stays under CELL / 2 so parallel rows keep a gap
TAPER = 0.25          # share of the body that narrows into the tail
MARGIN = 56           # card padding, same as the panels

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "github-snake-dark.svg": {
        "grid": ["#93c5fd1f", "#1a6b38", "#23913f", "#2fbf52", "#5fe878"],
        "surface": BG, "halo": ("#3b82f6", .28), "border": ("#ffffff", .12), "text": "#9fb3d9", "track": "#ffffff1f",
        "body": ("#38bdf8", "#1793d1"), "tail": "#0f6fae", "spot": "#e0f2fe", "eye": "#04102b", "shadow": ("#01040d", .7), "glow": .45,
    },
    "github-snake.svg": {
        "grid": ["#e6ebf2", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
        "surface": '<stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#eef4fb"/>',
        "halo": ("#60a5fa", .14), "border": ("#0f172a", .14), "text": "#475569", "track": "#0f172a1a",
        "body": ("#1793d1", "#0f78b0"), "tail": "#0b5c8a", "spot": "#e0f2fe", "eye": "#0b1020", "shadow": ("#0f172a", .35), "glow": .3,
    },
}
FLASH = "#38bdf8"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{contributionCount contributionLevel weekday}}}}}}"""


def fetch(user):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def grid_from(data):
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    cells = {}
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            cells[(col, day["weekday"])] = LEVELS.index(day["contributionLevel"])
    return cells, len(weeks)


# ---------- planning ----------
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def growth(total_food):
    return min(1.0, (MAX_LEN - BASE_LEN) / max(total_food, 1))


def route(path, length, goals, cols, bias, turn):
    """Cheapest walk from the snake's head to a goal: never reverses, and crosses its own body only as a last resort."""
    k = len(path) - 1
    last = {c: i for i, c in enumerate(path[-int(length) - 2:], max(0, len(path) - int(length) - 2))}
    d0 = DIRS.index((path[-1][0] - path[-2][0], path[-1][1] - path[-2][1]))
    heap, seen, n = [(0.0, 0, path[-1], d0, None)], set(), 0
    while heap:
        cost, _, pos, d, prev = heapq.heappop(heap)
        if d is None:  # a goal, already charged for its column
            steps = []
            while prev[1]:
                steps.append(prev[0])
                prev = prev[1]
            return steps[::-1]
        if (pos, d) in seen:
            continue
        seen.add((pos, d))
        node = (pos, prev)
        depth = 0 if prev is None else prev[2] + 1
        node = (pos, prev, depth)
        if depth and pos in goals:
            n += 1
            heapq.heappush(heap, (cost + bias * pos[0], n, pos, None, node))
        for nd, (dx, dy) in enumerate(DIRS):
            q = (pos[0] + dx, pos[1] + dy)
            if (nd + 2) % 4 == d or not (0 <= q[1] < 7 and 0 <= q[0] <= cols):
                continue
            hit = q in last and k + depth + 1 - last[q] <= length + 1
            n += 1
            heapq.heappush(heap, (cost + 1 + turn * (nd != d) + 60 * hit, n, q, nd, node))
    raise AssertionError("the grid is connected, so a goal is always reachable")


def walk(cells, cols, bias, turn):
    food = {c for c, lvl in cells.items() if lvl > 0}
    grow = growth(len(food))
    path = [(x, 3) for x in range(-ENTRY, 1)]
    eaten_at = {}
    if path[-1] in food:
        food.discard(path[-1])
        eaten_at[path[-1]] = len(path) - 1
    while food:
        for pos in route(path, BASE_LEN + grow * len(eaten_at), food, cols, bias, turn):
            path.append(pos)
            if pos in food:
                food.discard(pos)
                eaten_at[pos] = len(path) - 1
    if path[-1][0] < cols:
        path += route(path, BASE_LEN + grow * len(eaten_at), {(cols, y) for y in range(7)}, cols, 0, turn)
    # leave the card to the right, far enough that the whole body is outside before the loop restarts
    while path[-1][0] < cols + MAX_LEN + 4:
        path.append((path[-1][0] + 1, path[-1][1]))
    return path, eaten_at


def collisions(path, eaten_at):
    """How many steps put the head on a cell its body still covers."""
    grow, eats, hits = growth(len(eaten_at)), sorted(eaten_at.values()), 0
    for k, c in enumerate(path):
        length = int(BASE_LEN + grow * bisect.bisect_left(eats, k))
        hits += c in path[max(0, k - length):k]
    return hits


def plan(cells, cols):
    """Returns the path of cells and the step at which each food is eaten.
    Greedy food choice can box the snake in, so try a few left-to-right biases and keep the cleanest, then shortest, walk."""
    walks = [walk(cells, cols, bias, turn) for bias in (0, .3, .6, 1, 1.5, 2, 2.5, 4) for turn in (.2, .6, 1.2)]
    return min(walks, key=lambda w: (collisions(*w), len(w[0])))


# ---------- motion: every value is piecewise linear in time, so CSS keyframes at the stops reproduce it exactly ----------
def lerp(stops, t):
    """Value at step t of [(t, v0, v1, ...), ...]."""
    i = bisect.bisect_right(stops, t, key=lambda s: s[0])
    if i == 0:
        return stops[0][1:]
    if i == len(stops):
        return stops[-1][1:]
    a, b = stops[i - 1], stops[i]
    f = (t - a[0]) / (b[0] - a[0])
    return tuple(p + (q - p) * f for p, q in zip(a[1:], b[1:]))


def track(path):
    """Position and heading stops. Corners are cut into short arcs; straights need no stops at all."""
    xy = [(x * STEP + CELL / 2, y * STEP + CELL / 2) for x, y in path]
    pos, rot, angle = [(0, *xy[0])], [(0, 0)], 0
    for i in range(1, len(path) - 1):
        (ax, ay), (bx, by), (cx, cy) = path[i - 1], path[i], path[i + 1]
        cross = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
        if not cross:
            continue
        a, b, c = xy[i - 1], xy[i], xy[i + 1]
        before = (i - .5, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        after = (i + .5, (b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
        if pos[-1][0] < before[0]:
            pos.append(before)
            rot.append((before[0], angle))
        angle += 90 * cross
        pos += [(i, (before[1] + 2 * b[0] + after[1]) / 4, (before[2] + 2 * b[1] + after[2]) / 4), after]
        rot.append((after[0], angle))
    end = len(path) - 1
    return pos + [(end, *xy[-1])], rot + [(end, angle)]


def girth(i, length, end):
    """Scale stops for the segment i cells behind the head. length is [(step, body length)], which only grows."""
    def when(target):
        if target <= length[0][1]:
            return 0
        j = bisect.bisect_left(length, target, key=lambda s: s[1])
        if j == len(length):
            return None
        (t0, l0), (t1, l1) = length[j - 1], length[j]
        return t0 + (t1 - t0) * (target - l0) / (l1 - l0)

    def scale(ln):
        u = (ln - i) / (TAPER * ln)  # 0 at the tail tip, 1 where the body reaches full width
        return 0 if u < 0 else (TIP + (R - TIP) * math.sin(math.pi / 2 * min(u, 1))) / R

    stops = [(0, scale(length[0][1]))]
    for u in (0, .3, .65, 1):
        t = when(i / (1 - TAPER * u))
        if t is None:
            break
        if t > stops[-1][0]:
            if u == 0:
                stops.append((t, 0))  # not born yet
                t += .05
            stops.append((t, (TIP + (R - TIP) * math.sin(math.pi / 2 * u)) / R))
    return stops + [(end, scale(length[-1][1]))] if stops[-1][0] < end else stops


def mix(a, b, f):
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - f) + int(b[i:i + 2], 16) * f):02x}" for i in (1, 3, 5))


def num(v, digits=1):
    return f"{v:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{v:.0f}"


def still(path, eaten_at, cols):
    """The step shown without animation: the straightest pose with the snake on the grid and most boxes left."""
    eats = sorted(eaten_at.values())
    if not eats:
        return ENTRY + cols // 2
    lo, hi = eats[len(eats) // 4], eats[len(eats) * 2 // 5]

    def turns(k):
        return sum(path[i - 1][0] != path[i + 1][0] and path[i - 1][1] != path[i + 1][1] for i in range(max(1, k - MAX_LEN // 2), k + 1))
    return min(range(lo, hi + 1), key=lambda k: (path[k - BASE_LEN][0] < 0, turns(k), k))


def render(cells, cols, path, eaten_at, theme, pose=None):
    """The SVG's plain attributes draw the pose step; the CSS animation plays on top of them. So renderers without
    CSS animation, and readers who prefer reduced motion, get one clean frame."""
    end = len(path) - 1
    pose = still(path, eaten_at, cols) if pose is None else pose
    dur = end * DT
    eats = sorted(eaten_at.values())
    respawn = end - .4 / DT
    grid_w, grid_h = cols * STEP - GAP, 7 * STEP - GAP
    k = (W - 2 * MARGIN) / grid_w  # grid units -> card units
    top, hud = 44, 44 + grid_h * k + 34
    height = round(hud + 50)
    css, boxes, body, spots = [], [], [], []

    def pct(t, digits=2):
        return num(100 * t / end, digits) + "%"

    def keyframes(name, stops, fmt, digits=2):
        runs = []  # [times, value]: neighbouring stops that share a value share one rule
        for t, *v in stops:
            if runs and runs[-1][1] == fmt(*v):
                runs[-1][0] = [runs[-1][0][0], pct(t, digits)]
            else:
                runs.append([[pct(t, digits)], fmt(*v)])
        css.append(f"@keyframes {name}{{" + "".join(f"{','.join(ts)}{{{v}}}" for ts, v in runs) + "}")

    pos, rot = track(path)
    keyframes("m", pos, lambda x, y: f"transform:translate({num(x)}px,{num(y)}px)", 3)
    keyframes("h", rot, lambda a: f"transform:rotate({num(a)}deg)", 3)

    # boxes: flash cyan as the mouth arrives, fade to empty, and all come back just before the loop restarts
    g = theme["grid"]
    for n, ((cx, cy), lvl) in enumerate(sorted(cells.items())):
        box = f'<use href="#c" x="{cx * STEP}" y="{cy * STEP}"'
        t = eaten_at.get((cx, cy))
        if t is None:
            boxes.append(box + "/>")
            continue
        css.append(f"@keyframes b{n}{{0%,{pct(t - 1.3)},100%{{fill:{g[lvl]};stroke-width:0}}{pct(t - .8)}{{fill:{FLASH};stroke-width:3}}"
                   f"{pct(t + 1.5)},{pct(max(respawn, t + 1.5))}{{fill:{g[0]};stroke-width:0}}}}")
        now = g[lvl] if pose < t or pose > end - 2 else g[0]
        boxes.append(f'{box} fill="{now}" class="b" style="animation-name:b{n}"/>')

    # body: each segment replays the head's motion i cells later; its girth depends on how long the snake is by then
    grow = growth(len(eats))
    length = [(0, BASE_LEN)]
    for n, t in enumerate(eats, 1):
        length += [(t, length[-1][1])] if t > length[-1][0] else []
        length.append((t + .9, BASE_LEN + grow * n))
    for j in range(MAX_LEN * SUB, 0, -1):
        i = j / SUB
        if i > length[-1][1]:
            continue
        stops = girth(i, length, end)
        size = lerp(stops, pose)[0]
        x, y = lerp(pos, max(0, pose - i))
        band = .5 - .5 * math.cos(2 * math.pi * i / 4)  # soft dorsal bands, one every 4 cells
        color = mix(mix(*theme["body"], band), theme["tail"], (i / MAX_LEN) ** 1.5)
        keyframes(f"s{j}", stops, lambda s: f"transform:scale({num(s, 2)})")

        def segment(r, attrs):
            return (f'<g transform="translate({num(x)} {num(y)})" style="animation-delay:{num(i * DT, 3)}s">'
                    f'<circle r="{r}"{attrs} transform="scale({num(size, 2)})" style="animation-name:s{j}"/></g>')
        body.append(segment(R, f' fill="{color}"'))
        if j % SUB == 0:
            spots.append(segment(1.5, ""))

    hx, hy = lerp(pos, pose)
    c1, c2 = theme["body"]
    head = (f'<g class="m" transform="translate({num(hx)} {num(hy)})"><circle r="20" fill="url(#glow)"/>'
            f'<g class="h" transform="rotate({num(lerp(rot, pose)[0])})">'
            '<path class="tongue" d="M9 0H14M14 0l2.6-1.9M14 0l2.6 1.9" stroke="#fb7185" stroke-width="1.1" fill="none" stroke-linecap="round"/>'
            '<path d="M-5 -5.1C-2 -6.7 2.5 -6.5 6.4 -4C11.2 -1.8 11.2 1.8 6.4 4C2.5 6.5 -2 6.7 -5 5.1C-6.6 2 -6.6 -2 -5 -5.1Z" fill="url(#head)"/>'
            f'<path d="M-4 0C-1 -1.5 3 -1.3 6 0C3 1.3 -1 1.5 -4 0Z" fill="{theme["spot"]}" fill-opacity=".55"/>'
            + "".join(f'<g transform="translate(3 {s * 3.7})"><ellipse class="eye" rx="2.3" ry="1.9" fill="#fff"/><circle cx=".7" r="1.25" fill="{theme["eye"]}"/><circle cx="1.1" cy="-.45" r=".4" fill="#fff"/></g>'
                      f'<circle cx="8.3" cy="{s * 1.1}" r=".35" fill="{theme["eye"]}"/>' for s in (-1, 1))
            + '</g></g>')

    # HUD strip: legend on the left, share of boxes eaten on the right
    meal = [(0, 0)]
    for n, t in enumerate(eats, 1):
        if n % max(1, len(eats) // 40) == 0 or n == len(eats):
            meal.append((t, n / len(eats)))
    meal += [(max(respawn, meal[-1][0] + .01), meal[-1][1]), (end, 0)]
    keyframes("p", meal, lambda s: f"transform:scaleX({num(s, 3)})")
    text = f'y="{hud + 14:.0f}" style="font-size:17px;fill:{theme["text"]}"'
    legend = "".join(f'<rect x="{MARGIN + 46 + n * 22}" y="{hud:.0f}" width="17" height="17" rx="4" fill="{c}"/>' for n, c in enumerate(g))
    bar_w = 260
    bar_x = W - MARGIN - bar_w
    bar = (f'<rect x="{bar_x}" y="{hud + 4:.0f}" width="{bar_w}" height="9" rx="4.5" fill="{theme["track"]}"/>'
           f'<g clip-path="url(#bar)"><g transform="translate({bar_x} {hud + 4:.0f})">'
           f'<rect class="p" width="{bar_w}" height="9" fill="url(#fill)" transform="scale({num(lerp(meal, pose)[0], 3)} 1)"/></g></g>')

    style = (f"text{{font-family:{FONT}}}"
             f".b,.m,.h,.p,.w>g,.w circle{{animation:{dur:.2f}s linear infinite backwards}}.m,.w>g{{animation-name:m}}.h{{animation-name:h}}.p{{animation-name:p}}"
             ".b{stroke:#38bdf8;stroke-width:0}"
             ".tongue{transform-origin:9px 0;animation:t 1.1s ease-in-out infinite}@keyframes t{0%,50%,100%{transform:scaleX(0)}65%,72%,80%{transform:scaleX(1)}76%{transform:scaleX(.7)}}"
             ".eye{animation:e 4.3s linear infinite}@keyframes e{0%,95%,100%{transform:scaleY(1)}97.5%{transform:scaleY(.1)}}"
             + "".join(css) + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    halo, border, shadow = theme["halo"], theme["border"], theme["shadow"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="A snake eating the contribution graph, growing longer with every box it eats">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">{theme["surface"]}</linearGradient>
<radialGradient id="halo" cx=".85" cy=".1" r=".7"><stop offset="0" stop-color="{halo[0]}" stop-opacity="{halo[1]}"/><stop offset="1" stop-color="{halo[0]}" stop-opacity="0"/></radialGradient>
<radialGradient id="glow"><stop offset="0" stop-color="{FLASH}" stop-opacity="{theme["glow"]}"/><stop offset="1" stop-color="{FLASH}" stop-opacity="0"/></radialGradient>
<linearGradient id="head" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{mix(c1, "#ffffff", .25)}"/></linearGradient>
<linearGradient id="fill" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1793d1"/><stop offset="1" stop-color="{FLASH}"/></linearGradient>
<clipPath id="card"><rect width="{W}" height="{height}" rx="20"/></clipPath>
<clipPath id="bar"><rect x="{bar_x}" y="{hud + 4:.0f}" width="{bar_w}" height="9" rx="4.5"/></clipPath>
<rect id="c" width="{CELL}" height="{CELL}" rx="2.5"/>
<filter id="lift" filterUnits="userSpaceOnUse" x="-40" y="-20" width="{grid_w + 80}" height="{grid_h + 40}" color-interpolation-filters="sRGB"><feDropShadow dx="0" dy="1.6" stdDeviation="1.3" flood-color="{shadow[0]}" flood-opacity="{shadow[1]}"/></filter>
<style>{style}</style>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{height}" fill="url(#bg)"/><rect width="{W}" height="{height}" fill="url(#halo)"/>
<path d="M{MARGIN} {hud - 17:.0f}H{W - MARGIN}" stroke="{border[0]}" stroke-opacity="{border[1] * .7:.3f}"/>
<text x="{MARGIN}" {text}>Less</text>{legend}<text x="{MARGIN + 46 + 5 * 22 + 5}" {text}>More</text>
<text x="{bar_x - 16}" text-anchor="end" {text}>Eaten</text>{bar}
<g transform="translate({MARGIN} {top}) scale({k:.4f})">
<g fill="{g[0]}">{"".join(boxes)}</g>
<g filter="url(#lift)"><g class="w">{"".join(body)}</g><g class="w" fill="{theme["spot"]}" fill-opacity=".55">{"".join(spots)}</g>{head}</g>
</g>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{height - 1.5}" rx="19.25" fill="none" stroke="{border[0]}" stroke-opacity="{border[1]}" stroke-width="1.5"/>
</svg>'''


def main():
    user, out = sys.argv[1], sys.argv[2]
    data = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else fetch(user)
    cells, cols = grid_from(data)
    path, eaten_at = plan(cells, cols)

    # self-check: every move is one grid step, none reverses, and every contribution box gets eaten
    assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(path, path[1:]))
    assert all(a != c for a, c in zip(path, path[2:]))
    assert set(eaten_at) == {c for c, lvl in cells.items() if lvl > 0}

    os.makedirs(out, exist_ok=True)
    for name, theme in THEMES.items():
        with open(os.path.join(out, name), "w") as f:
            f.write(render(cells, cols, path, eaten_at, theme))
    print(f"{len(eaten_at)} boxes, {len(path)} steps, {(len(path) - 1) * DT:.1f}s loop, {collisions(path, eaten_at)} self-crossings -> {out}")


if __name__ == "__main__":
    main()
