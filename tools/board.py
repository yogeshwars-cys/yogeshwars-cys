"""The top of the picture: an open processor on the portfolio's board, seen through a lens, with the name standing on the silicon as pillars of light.

One unit is one cell of the silicon. The board lies in x and z, z runs towards the viewer, y is up.
"""

import base64
import io
import math
import random
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lettering import FONT

P2 = tuple[float, float]
P3 = tuple[float, float, float]

W, H = 1200, 640
YAW, PITCH, FOV = math.radians(-11), math.radians(48), math.radians(24)
FOCUS, FAR = np.array([1.0, 2.0, 3.0]), 412.0
CENTRE = (W / 2 + 10, 300)

DIE = (62.0, 14.5)      # half sizes in x and z
CAVITY = (69.0, 21.0)
LID = (83.0, 33.0)
BOARD, FLOOR, SILICON, TOP = 0.0, 1.2, 3.0, 7.0   # heights

fwd = np.array([math.sin(YAW) * math.cos(PITCH), -math.sin(PITCH), -math.cos(YAW) * math.cos(PITCH)])
right = np.array([math.cos(YAW), 0.0, math.sin(YAW)])
up = np.cross(right, fwd)
EYE = FOCUS - fwd * FAR
SCALE = W / 2 / math.tan(FOV / 2)


def see(x: float, y: float, z: float) -> P2:
    v = np.array([x, y, z]) - EYE
    depth = max(float(v @ fwd), 1.0)
    return CENTRE[0] + float(v @ right) / depth * SCALE, CENTRE[1] - float(v @ up) / depth * SCALE


def n(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".") if "." in f"{v:.1f}" else str(v)


def poly(points: list[P3], close: bool = True) -> str:
    return "M" + "L".join(f"{n(u)} {n(v)}" for u, v in (see(*p) for p in points)) + ("Z" if close else "")


def path(d: str, fill: str, extra: str = "") -> str:
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def stroke(d: str, colour: str, w: float, alpha: float = 1, extra: str = "") -> str:
    return f'<path d="{d}" stroke="{colour}" stroke-width="{n(w)}"{f" stroke-opacity={chr(34)}{alpha:g}{chr(34)}" if alpha < 1 else ""}{extra}/>'


def rounded(hx: float, hz: float, y: float, r: float, steps: int = 5) -> list[P3]:
    """A rounded rectangle, clockwise from the far left corner."""
    out: list[P3] = []
    for cx, cz, a0 in ((-hx + r, -hz + r, 180), (hx - r, -hz + r, 270), (hx - r, hz - r, 0), (-hx + r, hz - r, 90)):
        for k in range(steps + 1):
            a = math.radians(a0 + 90 * k / steps)
            out.append((cx + math.cos(a) * r, y, cz + math.sin(a) * r))
    return out


def ribbon(points: list[P2], w: float, y: float = BOARD) -> str:
    """A strip of copper of true width along a line on the board, mitred at the bends."""
    left, rite = [], []
    for k, (x, z) in enumerate(points):
        ax, az = points[max(k - 1, 0)]
        bx, bz = points[min(k + 1, len(points) - 1)]
        d1 = np.array([x - ax, z - az]) if k else np.array([bx - x, bz - z])
        d2 = np.array([bx - x, bz - z]) if k < len(points) - 1 else d1
        d1, d2 = d1 / (np.linalg.norm(d1) or 1), d2 / (np.linalg.norm(d2) or 1)
        m = np.array([-(d1 + d2)[1], (d1 + d2)[0]])
        m /= np.linalg.norm(m) or 1
        m *= w / 2 / max(float(m @ np.array([-d1[1], d1[0]])), 0.4)
        left.append((x + m[0], y, z + m[1]))
        rite.append((x - m[0], y, z - m[1]))
    return poly(left + rite[::-1])


def shifted(points: list[P2], by: float) -> list[P2]:
    """The same line moved sideways, so that lanes of a bus stay parallel round its bends."""
    out = []
    for k, (x, z) in enumerate(points):
        ax, az = points[max(k - 1, 0)]
        bx, bz = points[min(k + 1, len(points) - 1)]
        d1 = np.array([x - ax, z - az]) if k else np.array([bx - x, bz - z])
        d2 = np.array([bx - x, bz - z]) if k < len(points) - 1 else d1
        d1, d2 = d1 / np.linalg.norm(d1), d2 / np.linalg.norm(d2)
        m = np.array([-(d1 + d2)[1], (d1 + d2)[0]])
        m /= np.linalg.norm(m)
        m *= by / float(m @ np.array([-d1[1], d1[0]]))
        out.append((x + m[0], z + m[1]))
    return out


def box(x: float, z: float, w: float, d: float, h: float, y: float = BOARD) -> tuple[str, str, str]:
    """Top, front and the side that faces the lens."""
    a, b, c, e = x - w / 2, x + w / 2, z - d / 2, z + d / 2
    s = b if YAW < 0 else a
    return (poly([(a, y + h, c), (b, y + h, c), (b, y + h, e), (a, y + h, e)]),
            poly([(a, y, e), (b, y, e), (b, y + h, e), (a, y + h, e)]),
            poly([(s, y, c), (s, y, e), (s, y + h, e), (s, y + h, c)]))


def lane(d: str, core: float, power: float = 1) -> str:
    """A line of current. Its halo is a stack of wide faint strokes, which costs nothing to draw, unlike a blur."""
    halo = ((22, .05), (13, .08), (7.5, .16), (4, .34))
    return "".join(stroke(d, "#2f86ff" if w > 6 else "#6db8ff", w * core / 1.6, a * power) for w, a in halo) + stroke(d, "#eaf6ff", core, min(1, .95 * power))


def soft(shapes: str, layers: list[tuple[float, str, float]], small: int) -> str:
    """Shapes blurred ahead of time into a small picture, one colour over another. A live blur filter makes the page stall while it scrolls."""
    mask = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(mask)
    for one in shapes.split("M")[1:]:
        v = [float(k) for k in re.findall(r"-?[\d.]+", one)]
        draw.polygon(list(zip(v[::2], v[1::2])), fill=255)
    rgb, a = np.zeros((H, W, 3)), np.zeros((H, W, 1))
    for spread, colour, power in layers:
        k = np.asarray(mask.filter(ImageFilter.GaussianBlur(spread)), dtype=float)[..., None] / 255 * power
        c = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
        rgb, a = c * k + rgb * (1 - k), k + a * (1 - k)
    out = np.dstack([np.where(a > 0, rgb / np.maximum(a, 1e-6), 0), a * 255]).round().astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(out, "RGBA").resize((W // small, H // small), Image.LANCZOS).save(buf, "WEBP", quality=86, alpha_quality=92, method=6)
    return f'<image width="{W}" height="{H}" preserveAspectRatio="none" href="data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'


# ---------------------------------------------------------------------------

def name_cells(text: str, cols: int, rows: int) -> np.ndarray:
    """How much of each cell the letters cover, 0 to 1."""
    f = ImageFont.truetype(str(FONT), 600)
    f.set_variation_by_axes([90, 640])   # width, weight
    spacing = 34
    widths = [f.getlength(c) for c in text]
    img = Image.new("L", (int(sum(widths) + spacing * (len(text) - 1)), 600), 0)
    x, draw = 0.0, ImageDraw.Draw(img)
    for c, w in zip(text, widths):
        draw.text((x, 0), c, font=f, fill=255)
        x += w + spacing
    img = img.crop(img.getbbox())
    return np.asarray(img.resize((cols, rows), Image.BOX), dtype=np.float32) / 255


def board() -> tuple[str, str]:
    """Defs and drawing."""
    rng = random.Random(7)
    defs: list[str] = []
    out: list[str] = []

    # --- the board and its copper
    out.append(f'<rect width="{W}" height="{H}" fill="url(#b-board)"/>')
    dull: list[str] = []
    lit: list[tuple[str, float]] = []
    pads: list[str] = []
    leads_front: list[str] = []
    leads_far: list[str] = []
    rings: list[P2] = []

    def bus(pins: list[float], edge: float, sign: int, route: list[P2], pitch: float, on: dict[int, float], stop: bool = False) -> None:
        """Lanes from a row of pins, drawn together and led along a route. `sign` is 1 for the near edge and -1 for the far one."""
        c = (len(pins) - 1) / 2
        for k, x in enumerate(pins):
            off = (k - c) * pitch
            line = shifted(route, -off * sign)
            gx, gz = line[0]
            bend = gz - sign * abs(gx - x)
            pts = [(x, edge), (x, bend), (gx, gz), *line[1:]]
            pts = [p for i, p in enumerate(pts) if not i or math.dist(p, pts[i - 1]) > .01]
            if stop:
                rings.append(pts[-1])
            dull.append(ribbon(pts, .62))
            if k in on:
                lit.append((poly([(a, .05, b) for a, b in pts], close=False), on[k]))

    pitch = 3.2
    near = [(-(23.5) + k) * pitch for k in range(48)]
    ez, ex = LID[1] + 3.2, LID[0] + 3.2
    # Six groups leave the near edge and six the far one, turning by eighths as copper does.
    bus(near[0:8], ez, 1, [(-66, 50), (-66, 56), (-120, 110), (-120, 170)], 1.55, {2: .9, 5: .5})
    bus(near[8:16], ez, 1, [(-38, 50), (-38, 62), (-76, 100), (-76, 170)], 1.55, {1: .5})
    bus(near[16:24], ez, 1, [(-12, 49), (-12, 170)], 1.55, {3: 1, 4: .6})
    bus(near[24:32], ez, 1, [(14, 49), (14, 60), (34, 80), (34, 170)], 1.55, {6: .55})
    bus(near[32:40], ez, 1, [(40, 50), (40, 55), (74, 89), (74, 170)], 1.55, {2: .9, 3: .5})
    bus(near[40:48], ez, 1, [(66, 49), (110, 93), (160, 93)], 1.55, {5: .7})
    bus(near[0:8], -ez, -1, [(-66, -50), (-66, -58), (-110, -102), (-240, -102)], 1.55, {4: .8})
    bus(near[8:16], -ez, -1, [(-40, -50), (-40, -84), (-78, -122), (-78, -330)], 1.55, {2: .7, 6: .4})
    bus(near[16:24], -ez, -1, [(-13, -50), (-13, -72), (-13, -96)], 1.55, {}, stop=True)
    bus(near[24:32], -ez, -1, [(13, -50), (13, -92), (40, -119), (40, -330)], 1.55, {3: 1, 5: .5})
    bus(near[32:40], -ez, -1, [(40, -50), (40, -64), (84, -108), (84, -330)], 1.55, {1: .6})
    bus(near[40:48], -ez, -1, [(66, -50), (66, -56), (98, -88), (260, -88)], 1.55, {5: .8, 2: .45})
    for k, x in enumerate(near):
        leads_front += [poly([(x - .85, BOARD + .3, LID[1] - .5), (x + .85, BOARD + .3, LID[1] - .5), (x + .85, BOARD + .3, ez), (x - .85, BOARD + .3, ez)])]
        leads_far += [poly([(x - .85, BOARD + .3, -LID[1] + .5), (x + .85, BOARD + .3, -LID[1] + .5), (x + .85, BOARD + .3, -ez), (x - .85, BOARD + .3, -ez)])]
    for side in (-1, 1):
        for k in range(16):
            z = (k - 7.5) * pitch
            leads_far.append(poly([(side * (LID[0] - .5), .3, z - .85), (side * ex, .3, z - .85), (side * ex, .3, z + .85), (side * (LID[0] - .5), .3, z + .85)]))
            far = 6 + (k % 8) * 1.55 + (k // 8) * 22
            reach = ex + 10 + abs(k - 7.5) * 1.2
            pts = [(side * ex, z), (side * reach, z), (side * (reach + 26), z + (26 if k > 7 else -26)), (side * 260, z + (26 if k > 7 else -26))]
            dull.append(ribbon(pts, .62))
            if (side, k) in ((-1, 3), (1, 12), (-1, 11), (1, 5)):
                lit.append((poly([(a, .05, b) for a, b in pts], close=False), .7))

    out.append(path("".join(dull), "#4a90f2", ' fill-opacity=".42"'))
    # Copper pours: large quiet areas that keep the board from looking empty.
    for ring in rings:
        o, a = see(ring[0], 0, ring[1]), see(ring[0] + 1.1, 0, ring[1])
        b = see(ring[0], 0, ring[1] + 1.1)
        rx, ry = math.hypot(a[0] - o[0], a[1] - o[1]), abs(b[1] - o[1])
        pads.append(f'<ellipse cx="{n(o[0])}" cy="{n(o[1])}" rx="{n(rx)}" ry="{n(ry)}"/>')
    out.append(f'<g fill="#040a18" stroke="#8fbdf6" stroke-opacity=".6" stroke-width="1.3">{"".join(pads)}</g>')

    out.append(f'<g fill="none" stroke-linejoin="round" stroke-linecap="round">{"".join(lane(d, 1.7, p) for d, p in lit)}</g>')

    # --- the package
    shadow = poly([(p[0] + 5, 0, p[2] + 5) for p in rounded(LID[0] + 3, LID[1] + 3, 0, 5)])
    out.append(soft(shadow, [(14, "#01050f", .6)], 4))
    out.append(path("".join(leads_far + leads_front), "url(#b-steel)"))
    base, lid = rounded(*LID, BOARD + .5, 3), rounded(*LID, TOP, 3)
    m = len(base)
    # Its outer wall: only the panels that face the lens
    for k in range(m):
        a, b, c, d = base[k], base[(k + 1) % m], lid[(k + 1) % m], lid[k]
        pa, pb, pc = see(*a), see(*b), see(*c)
        if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) < 0:
            nx, nz = (b[2] - a[2]), -(b[0] - a[0])
            light = .5 + .5 * abs(nx) / (math.hypot(nx, nz) or 1)
            out.append(path(poly([a, b, c, d]), "#0a1630" if light < .7 else "#122a56", ' stroke="#0a1630" stroke-width=".6"'))
    hole = rounded(*CAVITY, TOP, 2.4)
    out.append(path(poly(lid) + poly(hole), "url(#b-lid)", ' fill-rule="evenodd"'))
    out.append(path(poly(lid) + poly(hole), "url(#b-sheen)", ' fill-rule="evenodd"'))
    # A groove round the lid, and the light its far edges catch
    out.append(f'<g fill="none" stroke-linejoin="round">{stroke(poly(rounded(LID[0] - 3, LID[1] - 3, TOP, 2.2)), "#9cc8ff", .8, .22)}{stroke(poly(rounded(CAVITY[0] + 2.2, CAVITY[1] + 2.2, TOP, 3)), "#050d1f", 1.4, .7)}</g>')
    out.append(f'<g fill="none" stroke="url(#b-rim)" stroke-linecap="round" stroke-linejoin="round">'
               f'<path d="{poly(lid)}" stroke-width="7" stroke-opacity=".16"/><path d="{poly(lid)}" stroke-width="3.2" stroke-opacity=".4"/><path d="{poly(lid)}" stroke-width="1.3"/></g>')

    # Small capacitors on the package, as on the processor of the site
    tops, bodies, ends, sides, shade = [], [], [], [], []
    for x in (-66 + 12 * k for k in range(12)):
        for z in (-26.6, 26.6):
            shade.append(poly([(x - 1.6, TOP, z - .6), (x + 2.4, TOP, z - .6), (x + 2.4, TOP, z + 1.6), (x - 1.6, TOP, z + 1.6)]))
            t, f, _ = box(x, z, 1.7, 1.7, 1, TOP)
            tops.append(t), bodies.append(f)
            for e in (-1, 1):
                t, f, s = box(x + e * 1.3, z, .9, 1.7, 1.1, TOP)
                ends.append(t), sides.append(f + s)
    out.append(path("".join(shade), "#030814", ' fill-opacity=".6"') + path("".join(bodies), "#0b1326") + path("".join(tops), "#2a3f66") + path("".join(sides), "#7c9ac8") + path("".join(ends), "#e4f0ff"))

    # --- inside: walls, floor, silicon
    defs.append(f'<clipPath id="b-hole"><path d="{poly(hole)}"/></clipPath>')
    inside = [path(poly(hole), "#040b1c")]
    low = rounded(*CAVITY, FLOOR, 2.4)
    for k in range(len(low)):
        a, b, c, d = low[k], low[(k + 1) % m], hole[(k + 1) % m], hole[k]
        pa, pb, pc = see(*a), see(*b), see(*c)
        if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) > 0:
            inside.append(path(poly([a, b, c, d]), "url(#b-wall)", ' stroke="#123a7c" stroke-width=".6"'))
    inside.append(path(poly(low), "url(#b-floor)"))
    ledge = [poly([(s * x - .55, FLOOR + .1, z0), (s * x + .55, FLOOR + .1, z0), (s * x + .55, FLOOR + .1, z1), (s * x - .55, FLOOR + .1, z1)]) for s, z0, z1 in ((1, -CAVITY[1] + 1, -CAVITY[1] + 3.4), (1, CAVITY[1] - 3.4, CAVITY[1] - 1)) for x in [(-28.5 + k) * 2.2 for k in range(58)]]
    inside.append(path("".join(ledge), "#8fb4e6", ' fill-opacity=".55"'))
    dx, dz = DIE
    slab = [(-dx, SILICON, -dz), (dx, SILICON, -dz), (dx, SILICON, dz), (-dx, SILICON, dz)]
    inside.append(path(poly([(-dx, FLOOR, dz), (dx, FLOOR, dz), (dx, SILICON, dz), (-dx, SILICON, dz)]), "#0d2450"))
    edge = dx if YAW < 0 else -dx
    inside.append(path(poly([(edge, FLOOR, -dz), (edge, FLOOR, dz), (edge, SILICON, dz), (edge, SILICON, -dz)]), "#081a3d"))
    inside.append(path(poly(slab), "url(#b-die)"))
    grid = "".join(poly([(x, SILICON, -dz), (x, SILICON, dz)], False) for x in np.arange(-dx + 2, dx, 2)) + "".join(poly([(-dx, SILICON, z), (dx, SILICON, z)], False) for z in np.arange(-dz + 2, dz, 2))
    inside.append(stroke(grid, "#5a9df5", .5, .2, ' fill="none"'))
    inside.append(stroke(poly(slab), "#8cc4ff", 1, .55, ' fill="none"'))
    out.append(f'<g clip-path="url(#b-hole)">{"".join(inside)}</g>')

    # --- the name
    cols, rows = 104, 19
    cover = name_cells("YOGESHWAR", cols, rows)
    sx, sz = 2 * 57.0 / cols, 2 * 11.2 / rows
    height = np.zeros((rows, cols))
    for r in range(rows):
        for c in range(cols):
            if cover[r, c] > .5:
                height[r, c] = 2.3 + 1.1 * rng.random() ** 2 + (.9 if rng.random() < .05 and r and cover[r - 1, c] > .5 else 0)
    # A few low cells at work around the letters
    small: list[str] = []
    for _ in range(150):
        x, z = rng.uniform(-dx + 2, dx - 2), rng.uniform(-dz + 1, dz - 1)
        c, r = int((x + 57) / sx), int((z + 11.2) / sz)
        if 0 <= c < cols and 0 <= r < rows and cover[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2].max() > .2:
            continue
        x, z = round(x), round(z)
        small.append(poly([(x + .1, SILICON, z + .1), (x + .9, SILICON, z + .1), (x + .9, SILICON, z + .9), (x + .1, SILICON, z + .9)]))
    out.append(path("".join(small[::3]), "#bfe2ff", ' fill-opacity=".75"') + path("".join(small[1::3] + small[2::3]), "#3f8ff5", ' fill-opacity=".5"'))
    letters: list[str] = []
    outline: list[str] = []
    gx, gz = sx * .06, sz * .06
    for r in range(rows):
        z0, z1 = -11.2 + r * sz + gz, -11.2 + (r + 1) * sz - gz
        t, f, s = [], [], []
        for c in range(cols):
            h = height[r, c]
            if not h:
                continue
            x0, x1 = -57 + c * sx + gx, -57 + (c + 1) * sx - gx
            y = SILICON + h
            t.append(poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]))
            f.append(poly([(x0, SILICON, z1), (x1, SILICON, z1), (x1, y, z1), (x0, y, z1)]))
            q = x1 if YAW < 0 else x0
            beside = height[r, c + 1] if YAW < 0 and c + 1 < cols else height[r, c - 1] if YAW > 0 and c else 0
            if beside < h:
                s.append(poly([(q, SILICON + beside, z0), (q, SILICON + beside, z1), (q, y, z1), (q, y, z0)]))
        if not t:
            continue
        # Light falls off down each row of pillars: along the way from its foot to its top as the lens sees it
        a, b, top = see(-57, SILICON, z1), see(57, SILICON, z1), see(-57, SILICON + 4, z1)
        ux, uy = b[0] - a[0], b[1] - a[1]
        l2 = ux * ux + uy * uy
        k = ((top[0] - a[0]) * -uy + (top[1] - a[1]) * ux) / l2
        defs.append(f'<linearGradient id="b-r{r}" gradientUnits="userSpaceOnUse" x1="{n(a[0])}" y1="{n(a[1])}" x2="{a[0] - uy * k:.2f}" y2="{a[1] + ux * k:.2f}"><stop offset="0" stop-color="#0f52c8"/><stop offset=".45" stop-color="#2f86f7"/><stop offset="1" stop-color="#a5d8ff"/></linearGradient>')
        outline += t + f
        letters.append(path("".join(s), "#1a62d8") + path("".join(f), f"url(#b-r{r})") + path("".join(t), "url(#b-tops)"))
    light = "".join(outline)
    # Bloom: wide and faint, then close and strong, then the letters, then a breath of light over them
    out.append(soft(light, [(30, "#2378ff", 1), (8, "#3f97ff", .78)], 4))

    # --- bond wires over the gap
    wires, lit_wires, tips = [], [], []
    for k in range(58):
        x = (-28.5 + k) * 2.2
        for s in (-1, 1):
            a, b = see(x, FLOOR + .2, s * (CAVITY[1] - 2.2)), see(x * .955, SILICON + .1, s * (dz - .7))
            top = see(x * .975, SILICON + 4.6, s * (CAVITY[1] - 5))
            d = f"M{n(a[0])} {n(a[1])}Q{n(top[0])} {n(top[1])} {n(b[0])} {n(b[1])}"
            wires.append((s, d))
            if rng.random() < .3:
                t = rng.uniform(.25, .75)
                q = lambda t: tuple((1 - t) ** 2 * a[i] + 2 * t * (1 - t) * top[i] + t * t * b[i] for i in (0, 1))
                lit_wires.append((s, "M" + "L".join(f"{n(q(v)[0])} {n(q(v)[1])}" for v in (max(t - .22, 0), t - .1, t, min(t + .1, 1)))))
    def loom(s: int) -> str:
        d, l = "".join(w for q, w in wires if q == s), "".join(w for q, w in lit_wires if q == s)
        return (f'<g fill="none" stroke-linecap="round">{stroke(d, "#5e86c4", 1.1, .75)}{stroke(l, "#4aa0ff", 6, .22)}{stroke(l, "#9fd3ff", 3.2, .4)}{stroke(l, "#f2f9ff", 1.4)}</g>')
    out.append(loom(-1))
    out.append("".join(letters) + soft(light, [(3, "#b4dcff", .34)], 2))
    out.append(loom(1))

    # --- air
    out.append(f'<ellipse cx="{CENTRE[0]}" cy="{CENTRE[1]}" rx="620" ry="250" fill="url(#b-air)"/>')
    out.append(f'<rect width="{W}" height="{H}" fill="url(#b-far)"/>')

    c = CENTRE
    a, b = see(-LID[0], TOP, -LID[1]), see(LID[0], TOP, LID[1])
    l0, l1 = see(-57, SILICON + 3, 0), see(57, SILICON + 3, 0)
    f0, f1 = see(0, 0, LID[1]), see(0, 0, ez)
    w0, w1 = see(0, TOP, -CAVITY[1]), see(0, FLOOR, -CAVITY[1])
    lin = lambda i, p, q, stops: f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{n(p[0])}" y1="{n(p[1])}" x2="{n(q[0])}" y2="{n(q[1])}">' + "".join(f'<stop offset="{o}" stop-color="{col}"' + (f' stop-opacity="{al}"' if al != 1 else "") + "/>" for o, col, al in stops) + "</linearGradient>"
    rad = lambda i, cx, cy, r, stops, t="": f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}"{t}>' + "".join(f'<stop offset="{o}" stop-color="{col}"' + (f' stop-opacity="{al}"' if al != 1 else "") + "/>" for o, col, al in stops) + "</radialGradient>"
    defs += [
        rad("b-board", 640, 300, 760, [(0, "#1550b8", 1), (.4, "#0e3a90", 1), (.75, "#0a2760", 1), (1, "#071a40", 1)]),
        lin("b-lid", a, b, [(0, "#2b4a7c", 1), (.2, "#16294c", 1), (.5, "#0d1a34", 1), (.8, "#122342", 1), (1, "#1c3660", 1)]),
        lin("b-sheen", (a[0] + 40, a[1]), (a[0] + 700, a[1] + 420), [(0, "#bfe0ff", 0), (.18, "#bfe0ff", .3), (.26, "#bfe0ff", .04), (.62, "#8fc2ff", 0), (.74, "#8fc2ff", .2), (.8, "#8fc2ff", 0)]),
        lin("b-rim", (a[0], 0), (b[0], 0), [(0, "#d8eeff", 1), (.16, "#ffffff", 1), (.34, "#78b8ff", .75), (.6, "#3f7fd8", .4), (.82, "#a8d6ff", .9), (1, "#5a9df5", .5)]),
        lin("b-steel", (0, f0[1] - 330), (0, f1[1]), [(0, "#5f86bd", 1), (.8, "#8fb0dc", 1), (1, "#dcebfb", 1)]),
        lin("b-wall", w0, w1, [(0, "#1d52a8", 1), (1, "#2f7df0", 1)]),
        rad("b-floor", c[0], c[1], 560, [(0, "#1559cf", 1), (.6, "#0c3a90", 1), (1, "#061c4a", 1)]),
        rad("b-die", c[0], c[1], 520, [(0, "#0d3f9e", 1), (.65, "#092a6c", 1), (1, "#061a45", 1)]),
        lin("b-tops", l0, l1, [(0, "#ffffff", 1), (.34, "#f3faff", 1), (.7, "#cfeaff", 1), (1, "#a6d9ff", 1)]),
        rad("b-air", c[0], c[1], 1, [(0, "#4a9bff", .2), (.5, "#2f7df6", .08), (1, "#2f7df6", 0)], f' gradientTransform="translate({c[0]} {c[1]})scale(620 250)translate(-{c[0]} -{c[1]})"'),
        lin("b-far", (0, 0), (0, 190), [(0, "#050a14", .8), (.45, "#050a14", .34), (1, "#050a14", 0)]),
        lin("b-foot", (0, H - 150), (0, H), [(0, "#050a14", 0), (.58, "#050a14", .62), (.93, "#050a14", 1), (1, "#050a14", 1)]),
    ]
    defs.append(f'<clipPath id="b-frame"><rect width="{W}" height="{H - 4}"/></clipPath>')
    return "".join(defs), f'<g clip-path="url(#b-frame)">{"".join(out)}</g><rect y="{H - 160}" width="{W}" height="160" fill="url(#b-foot)"/>'
