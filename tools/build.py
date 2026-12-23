"""Draws the profile picture (assets/profile.svg) and writes README.md around it.

    pip install uharfbuzz numpy pillow
    python tools/fetch_metrics.py   # refresh tools/metrics.json from GitHub (optional)
    python tools/build.py

The look of the portfolio: dark blue, white and ice-blue light, glass panes. The drawings of the projects move, and the cursor blinks.
GitHub cannot style a README, so the page is a column of pictures. Two things decide where it is cut:

- A browser redraws a whole picture for every frame if anything in it moves. So the big still parts are pictures of their own.
- Pictures that touch show a hairline between them at some screen scalings. So every cut runs through a clear gap between two panes.

    header.py     the terminal pane at the top with the greeting
    drawings.py   a drawing for each project
    motion.py     the loops, as CSS inside the pictures
    lettering.py  text as outlines
"""

import base64
import datetime as dt
import io
import json
import math
import re
from html import escape
from pathlib import Path

import numpy as np
from PIL import Image

import drawings
import header
from drawings import INK, QUIET, current, rect
from lettering import paragraph, say, width
from motion import reel

ROOT = Path(__file__).resolve().parent.parent
METRICS = ROOT / "tools" / "metrics.json"
REPOSITORIES = "https://github.com/yogeshwars-cys?tab=repositories"

W, EDGE, GAP = 1200, 56, 28
NIGHT, FAINT = "#050a14", "#93a5bf"

HEAD = "High performance at low compute"
SUMMARY = ("A third-year cyber security undergraduate working at the intersection of AI, security, systems, information "
           "retrieval and distributed computing, to build efficient and powerful solutions with a real-world impact. "
           "Author of CortexNET, HaDA and many more.")
FIELDS = ["Systems architecture and engineering", "Foundational AI primitives", "Edge computing frameworks", "Decentralized learning",
          "Neuromorphic research", "AI security and anomaly detection", "Information retrieval at the edge"]

PROJECTS = [
    {"title": "CortexNET", "note": "Flagship, Python", "draw": drawings.cortexnet,
     "text": "Lets a coding agent read only the code its next step needs. It shows an outline first, then hands over just the functions that matter.",
     "figure": "13 of 20", "means": "questions answered in one sitting by a small model on a 6\u00a0GB laptop GPU. Reading whole files, it answered none."},
    {"title": "SAMOS", "note": "Python and C", "draw": drawings.samos,
     "text": "Turns a phone, SSD or USB device into extra memory. Busy data stays in the laptop, the rest waits on the device.",
     "figure": "4.9 ms", "means": "typical time to fetch a record from a phone over USB"},
    {"title": "Vault", "note": "Dart", "draw": drawings.vault,
     "text": "Answers questions about private documents on your own devices, and keeps the names in them off the cloud.",
     "figure": "165 of 757", "means": "lines sent to a cloud model, with no names in them"},
    {"title": "SSE", "note": "Python", "draw": drawings.sse,
     "text": "Stops web attacks after learning only what normal traffic looks like. Every wrong verdict makes it better.",
     "figure": "98% to 7%", "means": "success of an attacker who keeps changing tactics"},
    {"title": "SABER", "note": "Python", "draw": drawings.saber,
     "text": "Works out which business records describe the same company. Built for the Amazon ML Challenge 2026.",
     "figure": "99.2%", "means": "of true matches among Indian records in the first 20 guesses, up from 83.5%"},
    {"title": "Autonomous Neighbourhood Watch", "note": "Go", "draw": drawings.anw,
     "text": "Devices that keep watch over each other with nobody in charge. Rumours raise suspicion, only direct evidence settles it.",
     "figure": "231 to 9", "means": "false \u201cit is dead\u201d alarms in simulated networks, once devices trust what they see over what they are told."},
]


def glass(x: float, y: float, w: float, h: float, r: float = 18) -> str:
    """A pane: a tint that lets the light behind it through, a sheen from the upper left, and a rim that catches it."""
    box = f'x="{x + .5:g}" y="{y + .5:g}" width="{w - 1:g}" height="{h - 1:g}" rx="{r:g}"'
    return (f'<rect {box} fill="#0a1730" fill-opacity=".62"/><rect {box} fill="url(#glass)"/><rect {box} fill="url(#sheen)"/>'
            f'<rect {box} fill="none" stroke="url(#edge)" stroke-width="1.2"/>'
            f'<rect x="{x + 22:g}" y="{y - 2.2:g}" width="{w * .6:g}" height="6" rx="3" fill="url(#glint)" fill-opacity=".2"/><rect x="{x + 22:g}" y="{y:g}" width="{w * .6:g}" height="1.7" fill="url(#glint)"/>')


def light(x: float, y: float, rx: float, ry: float, colour: str = "a", alpha: float = 1) -> str:
    return f'<ellipse cx="{x:g}" cy="{y:g}" rx="{rx:g}" ry="{ry:g}" fill="url(#light-{colour})" opacity="{alpha:g}"/>'


def place(art: str, x: float, y: float) -> str:
    return f'<g transform="translate({x:g} {y:g})">{art}</g>'


def result(p: dict, x: float, y: float, room: float, size: float = 40) -> str:
    """The figure, and beside it what it stands for."""
    w = width(p["figure"], size, "figure")
    words, last = paragraph(0, 0, p["means"], 17.5, room - w - 18, fill=QUIET, leading=1.3)
    return say(x, y, p["figure"], size, "figure", "#d9efff") + place(words, x + w + 18, y - last / 2 - size * .345 + 6)


def broad(p: dict, y: float, h: float, flip: bool) -> str:
    x, w, pad, art = EDGE, W - 2 * EDGE, 34, 560
    tx = x + pad if not flip else x + w - pad - (w - art - 3 * pad)
    ax = x + w - pad - art if not flip else x + pad
    room = w - art - 3 * pad
    out = [glass(x, y, w, h), place(p["draw"](art, h - 2 * pad + 4), ax, y + pad - 2)]
    size = 42
    title, last = paragraph(tx, y + pad + 32, p["title"], size, room, "display", leading=1.08)
    out += [title, say(tx, last + 32, p["note"], 17.5, "body", "#9fc4ee")]
    text, last = paragraph(tx, last + 74, p["text"], 20, room, fill=INK)
    out.append(text)
    words, end = paragraph(0, 0, p["means"], 17.5, room, fill=QUIET, leading=1.32)
    out += [say(tx, y + h - pad - end - 34, p["figure"], 46, "figure", "#d9efff"), place(words, tx, y + h - pad - end - 2)]
    assert last < y + h - pad - end - 34 - 44, (p["title"], "text runs into its figure")
    return "".join(out)


def card(p: dict, x: float, y: float, w: float, h: float) -> str:
    pad, art = 28, 214
    room = w - 2 * pad
    out = [glass(x, y, w, h), place(p["draw"](room, art), x + pad, y + pad - 4)]
    ty = y + pad + art + 50
    out += [say(x + pad, ty, p["title"], 36, "display"), say(x + w - pad, ty, p["note"], 17.5, "body", "#9fc4ee", "end")]
    text, last = paragraph(x + pad, ty + 38, p["text"], 19.5, room, fill=INK, leading=1.42)
    out += [text, result(p, x + pad, y + h - pad - 4, room)]
    assert last < y + h - pad - 48, (p["title"], "text runs into its figure")
    return "".join(out)


def fan(top: float, rows: list[float], x: float, end: float) -> str:
    """Lanes come down from the processor and turn off one by one, each to its own label."""
    out = []
    for k, y in enumerate(rows):
        lx = x - k * 11
        turn = 16
        d = f"M{lx:g} {top:g}V{y - turn:g}L{lx + turn:g} {y:g}H{end:g}"
        out.append(f'<path d="{d}" fill="none" stroke="url(#fall)" stroke-width="9" stroke-opacity=".16"/><path d="{d}" fill="none" stroke="url(#fall)" stroke-width="4.4" stroke-opacity=".34"/><path d="{d}" fill="none" stroke="url(#fall)" stroke-width="1.8" stroke-linejoin="round"/>')
        out.append(f'<circle cx="{end + 6:g}" cy="{y:g}" r="13" fill="url(#halo)"/><circle cx="{end + 6:g}" cy="{y:g}" r="5" fill="{NIGHT}" stroke="#eef8ff" stroke-width="2"/>')
    return "".join(out)


# ---------------------------------------------------------------------------

def load_metrics() -> dict:
    data = json.loads(METRICS.read_text(encoding="utf-8"))
    weeks = data["weeks"]
    first = next(k for k in range(len(weeks) - 26, len(weeks)) if weeks[k]["count"] > 0)
    data["recent"] = weeks[max(0, first - 1):]
    total = sum(data["languages"].values())
    top = list(data["languages"].items())[:6]
    rest = total - sum(v for _, v in top)
    data["share"] = [(k, v / total) for k, v in top] + ([("Other", rest / total)] if rest else [])
    return data


def day(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def metrics(data: dict, y: float, h: float) -> str:
    x, w, pad = EDGE, W - 2 * EDGE, 38
    left, right = x + pad, x + w - pad
    out = [glass(x, y, w, h)]
    tiles = [("contributions", "contributions in the last 12 months"), ("commits", "commits"), ("pull_requests", "pull requests"), ("public_repos", "public repositories")]
    at = [left, left + 336, left + 490, left + 668]
    for tx, (key, name) in zip(at, tiles):
        out += [say(tx, y + pad + 44, f"{data[key]:,}", 58, "figure", "#d9efff"), say(tx, y + pad + 76, name, 18, "body", QUIET)]

    # One series, so no legend: the title names it and only the peak carries its number
    weeks, top_y = data["recent"], y + pad + 142
    counts = [v["count"] for v in weeks]
    peak = max(range(len(counts)), key=lambda k: (counts[k], k))
    step = 10
    top = step * math.ceil((max(counts) + 1) / step)
    px0, px1, py0, py1 = left + 34, left + 590, top_y + 62, y + h - pad - 66
    out += [say(left, top_y, "Contributions by week", 21, "strong"), say(left, top_y + 26, f"{day(weeks[0]['start'])} to {day(data['as_of'])}", 16.5, "body", FAINT)]
    for tick in range(0, top + 1, step):
        ly = py1 - (py1 - py0) * tick / top
        out += [f'<path d="M{px0:g} {ly:.1f}H{px1:g}" stroke="#9cc4f5" stroke-opacity="{.34 if not tick else .1}"/>', say(px0 - 12, ly + 5.5, str(tick), 16, "body", FAINT, "end")]
    band, month = (px1 - px0) / len(weeks), None
    bw = band - 5
    out.append(f'<ellipse cx="{px0 + (peak + .5) * band:.0f}" cy="{py1 - 60:.0f}" rx="150" ry="120" fill="url(#halo)" opacity=".55"/>')
    for k, (week, c) in enumerate(zip(weeks, counts)):
        bx = px0 + k * band + 2.5
        if c:
            bh = (py1 - py0) * c / top
            r = min(4, bh)
            out.append(f'<path d="M{bx:.1f} {py1:g}v{-(bh - r):.1f}q0 {-r:g} {r:g} {-r:g}h{bw - 2 * r:.1f}q{r:g} 0 {r:g} {r:g}v{bh - r:.1f}z" fill="url(#bar{"-peak" if k == peak else ""})"/>')
            if k == peak:
                out.append(say(bx + bw / 2, py1 - bh - 10, str(c), 18, "strong", INK, "middle"))
        name = dt.date.fromisoformat(week["start"]).strftime("%b")
        if name != month:
            if month is not None or k + 2 < len(weeks) and dt.date.fromisoformat(weeks[k + 1]["start"]).strftime("%b") == name:
                out.append(say(bx, py1 + 26, name, 16, "body", FAINT))
            month = name

    # One measure over names, so one hue: the names say which is which
    lx, b0, b1 = left + 668, left + 788, right - 70
    out += [say(lx, top_y, "Languages by code size", 21, "strong"), say(lx, top_y + 26, f"share across {data['public_repos'] - len(data['excluded'])} public repositories", 16.5, "body", FAINT)]
    gap = (py1 - py0 + 14) / len(data["share"])
    for k, (name, part) in enumerate(data["share"]):
        ry = py0 - 4 + k * gap
        bw = max(6, (b1 - b0) * part / data["share"][0][1])
        out += [say(lx, ry + 14, name, 18, "body", INK), rect(b0, ry + 1, bw, 14, "url(#mist)" if name == "Other" else "url(#across)", 4), say(b0 + bw + 10, ry + 14, f"{part * 100:.1f}%", 17, "body", QUIET)]
    note = f"Public GitHub data as of {day(data['as_of'])}. {', '.join(data['excluded'])} is not counted in the languages, because it is mostly third-party code."
    out.append(say(left, y + h - pad + 8, note, 16, "body", FAINT))
    return "".join(out)


# ---------------------------------------------------------------------------

def grain(size: int = 128) -> str:
    """Fine noise, which keeps the long dark gradients from showing steps."""
    v = np.random.default_rng(9).random((size, size))
    img = Image.fromarray(np.dstack([np.where(v > .5, 255, 0), (np.abs(v - .5) * 2 * 7)]).astype(np.uint8), "LA")
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def gradient(name: str, stops: list[tuple], box: str = 'x1="0" y1="0" x2="1" y2="0"', kind: str = "linear") -> str:
    inner = "".join(f'<stop offset="{o:g}" stop-color="{c}"' + (f' stop-opacity="{a:g}"' if a < 1 else "") + "/>" for o, c, a in stops)
    return f'<{kind}Gradient id="{name}" {box}>{inner}</{kind}Gradient>'


def pool(name: str, x: float, y: float, rx: float, ry: float, colour: str = "a", alpha: float = 1) -> str:
    """The same light as a fill, for a pane that stands alone. It needs no clipping, which would be slow in a picture that moves."""
    stops = {"a": [(0, "#1f6bf0", .46), (.45, "#1a58cc", .2), (1, "#1a58cc", 0)], "b": [(0, "#4fa6ff", .2), (.5, "#2f7df6", .08), (1, "#2f7df6", 0)]}[colour]
    return gradient(name, [(o, c, a * alpha) for o, c, a in stops], f'gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate({x:g} {y:g})scale({rx:g} {ry:g})"', "radial")


def row(name: str, cards: list[tuple[float, float]], h: float, art: str, lights: list[tuple]) -> dict:
    """One row of project cards, with half a gap above and below. Cards are given as x and width."""
    pools = [pool(f"pool{n}", *v) for n, v in enumerate(lights)]
    fills = [NIGHT, *(f"url(#pool{n})" for n in range(len(lights)))]
    ground = "".join(f'<rect x="{x:g}" y="0" width="{w:g}" height="{h:g}" rx="18.5" fill="{f}"/>' for x, w in cards for f in fills)
    grit = "".join(f'<rect x="{x:g}" y="0" width="{w:g}" height="{h:g}" rx="18.5" fill="url(#grain)"/>' for x, w in cards)
    return {"name": name, "box": (EDGE, -GAP / 2, W - 2 * EDGE, h + GAP), "art": ground + art + grit, "defs": pools}


def panel(name: str, h: float, art: str, lights: list[tuple], above: float, below: float, frame: bool = True) -> dict:
    """A still piece of the board with rounded corners, as wide as the page."""
    body = (f'<g clip-path="url(#{name}-page)"><rect width="{W}" height="{h:g}" fill="{NIGHT}"/>{"".join(light(*v) for v in lights)}{art}<rect width="{W}" height="{h:g}" fill="url(#grain)"/></g>'
            + (f'<rect x=".6" y=".6" width="{W - 1.2}" height="{h - 1.2:g}" rx="19.4" fill="none" stroke="#8fb9f2" stroke-opacity=".22" stroke-width="1.2"/>' if frame else ""))
    return {"name": name, "box": (0, -above, W, h + above + below), "art": body, "defs": [f'<clipPath id="{name}-page"><rect width="{W}" height="{h:g}" rx="20"/></clipPath>']}


def sheets(data: dict) -> list[dict]:
    """The pictures of the page, from the top down."""
    # Who
    y = header.FOOT + 108
    head, last = paragraph(EDGE, y, HEAD, 58, 520, "display", leading=1.04)
    text, last = paragraph(EDGE, last + 56, SUMMARY, 21.5, 540, fill=INK, leading=1.48)
    rows = [y - 34 + k * (last - y + 28) / (len(FIELDS) - 1) for k in range(len(FIELDS))]
    y = round(last + 100)
    words, tall = "Top projects", y + 48
    turn, fro = W - EDGE - 60, EDGE + width(words, 44, "display") + 28
    # The line from the heading leaves the panel towards the projects
    lead = current(f"M{fro:.0f} {y - 14}H{turn - 18}L{turn} {y + 4}V{tall + 10}")
    art = glass(0, 0, W, tall, 19.5) + header.header(EDGE, W - EDGE) + head + text + fan(header.FOOT, rows, 716, 762) + "".join(say(790, r + 7, f, 21.5, "body", INK) for r, f in zip(rows, FIELDS)) + say(EDGE, y, words, 44, "display") + lead
    # Panels are wider than the rows of cards inside their pictures, so the same gap is a little more there
    half_gap = GAP / 2 * W / (W - 2 * EDGE)
    page = [panel("top", tall, art, [(900, 130, 620, 380, "a", .8), (160, tall - 60, 480, 330, "b"), (turn, tall, 420, 200, "a", .6)], 0, half_gap, frame=False)]

    # What
    first, *middle, final = PROJECTS
    full, half = W - 2 * EDGE, (W - 2 * EDGE - GAP) / 2
    page.append(row("cortexnet", [(EDGE, full)], 414, broad(first, 0, 414, False), [(980, 120, 520, 330), (120, 420, 420, 330, "b")]))
    for k in range(0, len(middle), 2):
        pair, right = middle[k:k + 2], EDGE + half + GAP
        page.append(row("-".join(p["title"].lower() for p in pair), [(EDGE, half), (right, half)], 458, card(pair[0], EDGE, 0, half, 458) + card(pair[1], right, 0, half, 458),
                        [(300 if k else 1010, 170, 520, 360, "a", .9), (1000 if k else 200, 330, 420, 300, "b")]))
    page.append(row("anw", [(EDGE, full)], 414, broad(final, 0, 414, True), [(330, 190, 560, 340)]))

    # How much, and where next
    y = 84
    art = say(EDGE, y, "Metrics", 44, "display") + metrics(data, y + 34, 556)
    y += 34 + 556 + 78
    words = "All repositories"
    end = EDGE + width(words, 34, "display")
    art += say(EDGE, y, words, 34, "display") + current(f"M{end + 26:.0f} {y - 11:g}H{W - EDGE - 16:g}") + f'<path d="M{W - EDGE - 28:g} {y - 22:g}l12 11l-12 11" fill="none" stroke="#eef8ff" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
    page.append(panel("metrics", y + 56, art, [(420, 438, 640, 380), (1060, 238, 460, 320, "b"), (900, y, 520, 160, "a", .8)], half_gap, 0))

    clear = [(0, "#2f7df6", .5), (.5, "#2468dc", .2), (1, "#2468dc", 0)]
    box = 'x1="0" y1="0" x2=".7" y2="1"'
    defs = [
        gradient("light-a", [(0, "#1f6bf0", .46), (.45, "#1a58cc", .2), (1, "#1a58cc", 0)], "", "radial"),
        gradient("light-b", [(0, "#4fa6ff", .2), (.5, "#2f7df6", .08), (1, "#2f7df6", 0)], "", "radial"),
        gradient("halo", clear, "", "radial"),
        gradient("glass", [(0, "#a9d2ff", .17), (.42, "#5a94ee", .05), (1, "#3a78e6", .13)], box),
        gradient("sheen", [(0, "#d9edff", 0), (.13, "#d9edff", .075), (.2, "#d9edff", .012), (.56, "#d9edff", 0), (.68, "#d9edff", .04), (.73, "#d9edff", 0)], 'x1="0" y1="0" x2="1" y2=".8"'),
        gradient("edge", [(0, "#e4f3ff", .7), (.3, "#8fb9f2", .2), (.7, "#8fb9f2", .12), (1, "#b4d8ff", .42)], box),
        gradient("glint", [(0, "#eef8ff", 0), (.28, "#ffffff", .95), (.6, "#9fd0ff", .4), (1, "#9fd0ff", 0)], 'x1="0" y1="0" x2="1" y2="0"'),
        gradient("pane", [(0, "#9cc8ff", .15), (.55, "#5a94ee", .05), (1, "#3a78e6", .12)], box),
        gradient("rim", [(0, "#cfe7ff", .55), (.5, "#8fb9f2", .14), (1, "#b4d8ff", .32)], box),
        gradient("ice", [(0, "#8cc4ff", .8), (1, "#e4f3ff", 1)]),
        gradient("azure", [(0, "#a9d8ff", 1), (1, "#2f7df6", 1)], 'x1="0" y1="0" x2="1" y2="1"'),
        gradient("mist", [(0, "#9cbef0", .2), (1, "#9cbef0", .4)]),
        gradient("scan", [(0, "#4a9fff", 0), (.8, "#6db8ff", .2), (.97, "#cfe7ff", .5), (1, "#cfe7ff", 0)], 'x1="0" y1="0" x2="0" y2="1"'),
        gradient("hit", [(0, "#ffffff", 0), (.5, "#ffffff", 1), (1, "#ffffff", 0)], 'x1="0" y1="0" x2="0" y2="1"'),
        gradient("across", [(0, "#2f7df6", 1), (1, "#a9d8ff", 1)]),
        gradient("bar", [(0, "#8cc8ff", 1), (1, "#2468dc", 1)], 'x1="0" y1="0" x2="0" y2="1"'),
        gradient("bar-peak", [(0, "#f4faff", 1), (.5, "#8cc8ff", 1), (1, "#2f7df6", 1)], 'x1="0" y1="0" x2="0" y2="1"'),
        gradient("fall", [(0, "#5a94e6", .7), (.3, "#8fc8ff", .85), (1, "#eef8ff", 1)], f'gradientUnits="userSpaceOnUse" x1="0" y1="{header.FOOT}" x2="0" y2="{rows[-1]:g}"'),
        f'<pattern id="grain" width="128" height="128" patternUnits="userSpaceOnUse"><image width="128" height="128" href="data:image/png;base64,{grain()}"/></pattern>',
    ]
    for one in page:
        x, y, w, h = one["box"]
        needed = set(re.findall(r'#([\w-]+)', one["art"]))
        kept = "".join(d for d in [*defs, *one["defs"]] if re.search(r'id="([^"]+)"', d)[1] in needed)
        one["svg"] = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:.2f}" viewBox="{x:g} {y:.2f} {w:g} {h:.2f}">{reel.style(one["art"])}<defs>{kept}</defs>{one["art"]}</svg>\n'
    return page


def readme(data: dict, page: list[dict]) -> str:
    says = {p["title"].lower(): f"{p['title']}: {p['text']} {p['figure']} {p['means'].rstrip('.')}." for p in PROJECTS}
    says["anw"] = says.pop(PROJECTS[-1]["title"].lower())
    alt = {"top": f"{header.WORDS} {HEAD}. {SUMMARY} Fields: {', '.join(FIELDS)}. Top projects.",
           "metrics": f"Metrics: {data['contributions']} contributions in the last 12 months, {data['commits']} commits, {data['pull_requests']} pull requests, {data['public_repos']} public repositories."}
    # align="top" closes the gap that a line of text would leave under each strip
    images = "".join(f'<img src="assets/{s["name"]}.svg" width="100%" align="top" alt="{escape(alt.get(s["name"]) or " ".join(says[n] for n in s["name"].split("-")))}">' for s in page)
    return f'<a href="{REPOSITORIES}">{images}</a>\n'


def main() -> None:
    data = load_metrics()
    page = sheets(data)
    folder = ROOT / "assets"
    for s in page:
        (folder / f"{s['name']}.svg").write_text(s["svg"], encoding="utf-8", newline="\n")
        print(f"assets/{s['name']}.svg, {len(s['svg']) / 1000:.0f} kB")
    (ROOT / "README.md").write_text(readme(data, page), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
