"""One small drawing for each project, playing what it does in a loop. Without the movement each is a finished still picture.

Each returns SVG for a pane of the given size. Its movement is collected in motion.reel.
"""

import math
import random

from lettering import say
from motion import SOFT, appear, reel

ICE, QUIET, INK = "#cfe7ff", "#b7c5d8", "#e6eef8"


def rect(x: float, y: float, w: float, h: float, fill: str, r: float = 3, extra: str = "") -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:g}" fill="{fill}"{extra}/>'


def dot(x: float, y: float, r: float, fill: str, extra: str = "") -> str:
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:g}" fill="{fill}"{extra}/>'


def wire(d: str, colour: str = "#8fbcf5", alpha: float = .5, w: float = 1.6) -> str:
    return f'<path d="{d}" fill="none" stroke="{colour}" stroke-opacity="{alpha:g}" stroke-width="{w:g}" stroke-linecap="round" stroke-linejoin="round"/>'


def current(d: str) -> str:
    """A line that carries something: white inside, blue around."""
    return wire(d, "#3f95ff", .16, 11) + wire(d, "#6db8ff", .34, 5.5) + wire(d, "#eef8ff", 1, 2)


def group(art: str, play: str = "", extra: str = "") -> str:
    return f"<g{play}{extra}>{art}</g>"


def pulse(d: str, start: float, end: float, seconds: float, delay: float = 0, long: float = 16, strong: bool = True) -> str:
    """A spark that runs along a line between two moments of the loop. Not there in the still picture."""
    frames = {start: f"stroke-dashoffset:{long:g};opacity:1", end - .1: "stroke-dashoffset:-100;opacity:1", end: "stroke-dashoffset:-100;opacity:0"}
    if start:
        frames |= {0: f"stroke-dashoffset:{long:g};opacity:0", start - .1: f"stroke-dashoffset:{long:g};opacity:0"}
    if end < 100:
        frames[100] = "stroke-dashoffset:-100;opacity:0"
    line = lambda c, a, w: f'<path d="{d}" pathLength="100" stroke="{c}" stroke-opacity="{a:g}" stroke-width="{w:g}"/>'
    lines = line("#4a9fff", .4, 8) + line("#f4faff", 1, 2.6) if strong else line("#4a9fff", .35, 5) + line("#cfe7ff", .95, 1.8)
    return group(lines, reel.play(frames, seconds, "linear", delay), f' fill="none" stroke-linecap="round" stroke-dasharray="{long:g} 200" opacity="0"')


def drawn(d: str, start: float, over: float, seconds: float) -> str:
    """A lit line that draws itself, and stays until the loop ends."""
    off, on = "stroke-dashoffset:100;opacity:0", "stroke-dashoffset:0;opacity:1"
    frames = {0: off, start: off, start + .1: "stroke-dashoffset:100;opacity:1", start + over: on, 93: on, 96: "stroke-dashoffset:0;opacity:0", 100: "stroke-dashoffset:0;opacity:0"}
    return group(current(d).replace("<path ", '<path pathLength="100" '), reel.play(frames, seconds, SOFT), ' stroke-dasharray="100 100"')


def pane(x: float, y: float, w: float, h: float) -> str:
    return rect(x + .5, y + .5, w - 1, h - 1, "url(#pane)", 10, ' stroke="url(#rim)"')


def label(x: float, y: float, words: str, at: str = "start") -> str:
    return say(x, y, words, 17, "body", QUIET, at)


def halo(x: float, y: float, r: float) -> str:
    return dot(x, y, r, "url(#halo)")


def cortexnet(W: float, H: float) -> str:
    """The file is read once, its outline appears on the other side, then the one body that the next step needs is handed over."""
    T = 9
    rng = random.Random(4)
    a, top = W * .43, 34
    out = [label(4, 18, "The file"), label(W - 4, 18, "What the model reads", "end"), pane(0, top, a, H - top), pane(W - a, top, a, H - top)]
    blocks, need = [3, 2, 3, 3, 2], 2
    step = (H - top - 34) / (sum(blocks) + len(blocks) * 1.45)
    y, slot, link = top + 22, top + 26, (0, 0)
    room = H - top - 46
    out.append(rect(1, top + 1, a - 2, 44, "url(#scan)", 9, ' opacity="0"' + reel.play({0: "transform:none;opacity:0", 2: "transform:none;opacity:0", 4: "opacity:1", 25: "opacity:1", 27: f"transform:translateY({room:.0f}px);opacity:0", 100: f"transform:translateY({room:.0f}px);opacity:0"}, T)))
    for b, body in enumerate(blocks):
        w = rng.uniform(.38, .62) * a
        seen = 2 + 25 * (y - top - 14) / room
        out.append(rect(20, y, w, 8, "url(#ice)") + rect(W - a + 20, slot, w, 8, "url(#ice)", 3, appear(seen, 94, T, shift=-12)))
        for k in range(1, body + 1):
            lw = rng.uniform(.34, .66) * a
            out.append(rect(40, y + k * step, lw, 7, "url(#mist)"))
            if b == need:
                out.append(rect(40, y + k * step, lw, 7, "url(#azure)", 3, appear(29 + k, 94, T)))
                out.append(rect(W - a + 40, slot + k * step, lw, 7, "url(#azure)", 3, appear(41 + k * 2.4, 94, T, shift=-14)))
        if b == need:
            link = (y + step * 2 + 3, slot + step * 2 + 3)
        y += (body + 1.45) * step
        slot += (body + 1.75) * step if b == need else 30
    m, (y0, y1) = W / 2, link
    d = f"M{a + 8:.0f} {y0:.0f}H{m - 14:.0f}L{m + 14:.0f} {y1:.0f}H{W - a - 8:.0f}"
    out.append(wire(d, alpha=.3) + group(halo(m, (y0 + y1) / 2, 60) + current(d) + pulse(d, 0, 100, 1.5, long=26), appear(34, 94, T)))
    return "".join(out)


def samos(W: float, H: float) -> str:
    """The working part stays in the laptop. The rest waits on a phone, and a record comes over the cable when it is needed."""
    out, a, top, b = [], W * .5, 34, W * .27
    out += [label(4, 18, "Laptop memory"), label(W - 4, 18, "Phone", "end"), pane(0, top, a, H - top), pane(W - b, top, b, H - top)]
    size, gap = 20, 6
    holes = []
    cols = int((a - 32 + gap) // (size + gap))
    rows = int((H - top - 32 + gap) // (size + gap))
    x0, y0 = (a - cols * (size + gap) + gap) / 2, top + (H - top - rows * (size + gap) + gap) / 2
    hot = cols // 2
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * (size + gap), y0 + r * (size + gap)
            if c >= hot:
                holes.append((x, y))
                continue
            busy = reel.play({0: "opacity:1", 45: "opacity:1", 62: "opacity:.5", 100: "opacity:1"}, 2.8, "ease-in-out", -((c * 5 + r * 3) % 7) * .4)
            out.append(rect(x, y, size, size, "url(#azure)", 4, busy))
    pc = int((b - 32 + gap) // (size + gap))
    p0 = W - b + (b - pc * (size + gap) + gap) / 2
    back = rows // 2
    for r in range(rows):
        for c in range(pc):
            x, y = p0 + c * (size + gap), y0 + r * (size + gap)
            if (r, c) == (back, 0):
                holes.append((x, y))
            else:
                out.append(rect(x, y, size, size, "url(#mist)", 4))
    # The empty places are one shape, which is quicker to draw than twenty dashed ones
    out.append('<path fill="none" stroke="#9cc4f5" stroke-opacity=".45" stroke-dasharray="3 3" d="' + "".join(f"M{x + 4.6:.1f} {y + .6:.1f}h10.8q4 0 4 4v10.8q0 4 -4 4h-10.8q-4 0 -4 -4v-10.8q0 -4 4 -4z" for x, y in holes) + '"/>')
    y, m = y0 + back * (size + gap) + size / 2, (a + W - b) / 2 - size / 2
    phone, laptop = f"transform:translateX({p0 - m:.0f}px)", f"transform:translateX({x0 + hot * (size + gap) - m:.0f}px)"
    out.append(current(f"M{a + 8:.0f} {y:.0f}H{W - b - 8:.0f}"))
    out.append(group(halo(m + size / 2, y, 46) + rect(m, y - size / 2, size, size, "#f4faff", 4), reel.play({0: phone, 12: phone, 36: laptop, 62: laptop, 86: phone, 100: phone}, 6, SOFT)))
    return "".join(out)


def vault(W: float, H: float) -> str:
    """A document stays on the owner's devices. A few lines go out, with the names taken away."""
    T = 7.5
    out, a, top, b = [], W * .52, 34, W * .33
    rows = [(.2, .16, .34), (0, 0, .74), (.14, .2, .26), (0, 0, .62), (.28, .16, .24)]
    out += [label(4, 18, "Your devices"), label(W - 4, 18, "Cloud model", "end"), pane(0, top, a, H - top), pane(W - b, top, b, H - top)]
    step = (H - top - 44) / (len(rows) - 1)
    sent = [0, 2, 4]
    for i, (l, name, r) in enumerate(rows):
        y, x, go = top + 18 + i * step, 18, i in sent
        fill = "url(#ice)" if go else "url(#mist)"
        room = a - 36
        if not go:
            out.append(rect(x, y, r * room, 8, fill))
            continue
        at = 5 + sent.index(i) * 17
        kept = reel.play({0: "opacity:0", at: "opacity:0", at + 5: "opacity:1", at + 18: "opacity:1", at + 26: "opacity:0", 100: "opacity:0"}, T, "ease-in-out")
        out.append(rect(x, y, l * room, 8, fill) + rect(x + l * room + 6, y - 3, name * room, 14, "url(#azure)", 4) + rect(x + (l + name) * room + 12, y, r * room, 8, fill))
        out.append(rect(x + l * room + 2, y - 7, name * room + 8, 22, "none", 7, ' stroke="#e4f3ff" stroke-width="1.6" opacity="0"' + kept))
        s, x2 = (b - 32) / room / .78, W - b + 14
        words = rect(x2, y, l * room * s, 8, "url(#ice)") + rect(x2 + l * room * s + 4, y - 2.4, name * room * s, 13, "none", 4, ' stroke="#9cc4f5" stroke-opacity=".7" stroke-width="1.2" stroke-dasharray="3 3"') + rect(x2 + (l + name) * room * s + 8, y, r * room * s, 8, "url(#ice)")
        d = f"M{a + 8:.0f} {y + 4:.0f}H{W - b - 8:.0f}"
        out.append(wire(d, alpha=.25) + drawn(d, at + 7, 7, T) + pulse(d, at + 7, at + 17, T, long=30) + group(words, appear(at + 14, 93, T, shift=-10)))
    return "".join(out)


def sse(W: float, H: float) -> str:
    """Requests stream through the gate. The odd ones stop at it and go no further."""
    top, gate, site = 34, W * .52, W * .78
    out = [label(4, 18, "Requests"), label(gate, 18, "SSE", "middle"), label(W - 4, 18, "Your website", "end")]
    lanes = [top + 14 + k * (H - top - 28) / 4 for k in range(5)]
    odd = {1: '<path d="M-11 -10h22l-11 20z" fill="#f4faff"/>', 3: '<path d="M0 -12l12 12l-12 12l-12 -12z" fill="#f4faff"/>'}
    out.append(pane(site, top, W - site, H - top))
    for k in range(4):
        y = top + 24 + k * (H - top - 30) / 4
        out.append(rect(site + 16, y, (W - site - 32) * (.62 if k % 2 else .94), 8, "url(#mist)"))
    run, n = site - 8 - 28 - 4, 5
    halt = 100 * (gate - 42) / run
    here = f"transform:translateX({gate - 42:.0f}px)"
    through = {0: "transform:none;opacity:0", 7: "opacity:1", 92: "opacity:1", 100: f"transform:translateX({run:.0f}px);opacity:0"}
    stopped = {0: "transform:none;opacity:0", 7: "opacity:1", halt: here + ";opacity:1", halt + 5: here + ";opacity:1", halt + 9: here + ";opacity:0", 100: here + ";opacity:0"}
    flash = {0: "opacity:0", halt - 2: "opacity:0", halt + 1: "opacity:1", halt + 12: "opacity:0", 100: "opacity:0"}
    glow = []
    for k, y in enumerate(lanes):
        out.append(wire(f"M4 {y:.0f}H{site - 8:.0f}", alpha=.2))
        T, phase = (6.6, 7.4, 6.2, 7, 6.8)[k], (.02, .1, .13, .06, .17)[k]
        still = halt / 100 % (1 / n)
        for j in range(n):
            part = j / n + (still if k in odd else phase)
            # The two odd ones take turns at the gate
            late = -(part + (.5 if k == 3 else 0)) * T
            if k in odd and abs(part - halt / 100) < .01:
                glow.append(rect(gate - 7, y - 26, 14, 52, "url(#hit)", 7, reel.play(flash, T, "linear", late)) + dot(gate - 6, y, 40, "url(#halo)", reel.play(flash, T, "linear", late)))
                glow.append(f'<g transform="translate(18 {y:.0f})"><g transform="translate({gate - 42:.0f} 0)"{reel.play(stopped, T, "linear", late)}>{odd[k]}</g></g>')
            else:
                out.append(rect(4, y - 5, 28, 10, "url(#azure)", 5, f' transform="translate({part * run:.0f} 0)"' + reel.play(through, T, "linear", late)))
    out.append(rect(gate - 7, top, 14, H - top, "url(#azure)", 7, ' fill-opacity=".7"'))
    return "".join(out + glow)


def saber(W: float, H: float) -> str:
    """Two lists of businesses. Records are compared, and those that describe the same one are joined, whatever they are called."""
    T = 8
    top, a, rows = 34, W * .36, 5
    out = [label(4, 18, "One list"), label(W - 4, 18, "Another list", "end"), pane(0, top, a, H - top), pane(W - a, top, a, H - top)]
    step = (H - top - 40) / (rows - 1)
    ys = [top + 20 + k * step for k in range(rows)]
    pairs = {0: 1, 1: 3, 3: 0, 4: 4}
    size = [(.5, .3), (.34, .44), (.6, .2), (.42, .3), (.3, .5)]
    back = {v: k for k, v in pairs.items()}
    when = {i: 6 + m * 13 for m, i in enumerate(pairs)}
    link = lambda i, j: f"M{a + 8:.0f} {ys[i]:.0f}L{W - a - 8:.0f} {ys[j]:.0f}"
    for m, (i, j) in enumerate(((0, 0), (1, 1), (2, 1), (2, 4), (3, 3), (4, 3))):
        out.append(wire(link(i, j), alpha=.18, w=1.3) + pulse(link(i, j), 0, 34, 3.2, -m * 1.15, strong=False))
    out.append(halo(W / 2, (top + H) / 2, 78))
    for i, j in pairs.items():
        out.append(drawn(link(i, j), when[i], 9, T))
    for k, y in enumerate(ys):
        for x, key, one in ((16, k, k in pairs), (W - a + 16, back.get(k, 2), k in back)):
            p, q = size[key]
            # The same business is written a little differently in the second list
            p, q = (p, q) if x < W / 2 else (p * .86, q * 1.12)
            room = a - 40
            words = rect(x, y - 4.5, p * room, 9, "url(#ice)" if one else "url(#mist)") + rect(x + p * room + 7, y - 4.5, q * room, 9, "url(#azure)" if one else "url(#mist)")
            out.append(group(words, appear(when[key] + (0 if x < W / 2 else 6), 93, T, low=.32)) if one else words)
    return "".join(out)


def anw(W: float, H: float) -> str:
    """Nine devices watch each other. One fails, two neighbours check it for themselves, and new links close the gap."""
    T = 10
    cx, cy = W / 2, H / 2 + 2
    at = [(cx + math.cos(a) * W * .43 * r, cy + math.sin(a) * H * .39 * r) for i in range(9) for a, r in [((i / 9) * 6.283 - 1.2, 1 if i % 2 else .8)]]
    slow, dead, out = 7, 2, []
    line = lambda a, b: f"M{at[a][0]:.0f} {at[a][1]:.0f}L{at[b][0]:.0f} {at[b][1]:.0f}"
    pairs = [(i, (i + s) % 9) for i in range(9) for s in (1, 2)]
    lost = [p for p in pairs if dead in p or p == (dead - 1, dead + 1)]
    alive = reel.play({0: "opacity:1", 20: "opacity:1", 23: "opacity:0", 95: "opacity:0", 99: "opacity:1", 100: "opacity:1"}, T)
    out.append(group("".join(wire(line(*p), alpha=.4) for p in lost), alive, ' opacity="0"'))
    kept = [p for p in pairs if p not in lost]
    out += [wire(line(*p), alpha=.4) for p in kept]
    # Rumours go round all the time
    out += [pulse(line(*(p if k % 2 else p[::-1])), 0, 40, 3.4 + k % 3 * .5, -k * .83, strong=False) for k, p in enumerate(kept)]
    out += [pulse(line(1, dead), 27, 34, T, long=24), pulse(line(3, dead), 30, 37, T, long=24)]
    out += [drawn(line(1, 4), 42, 9, T), drawn(line(0, 4), 47, 9, T)]
    for i, (x, y) in enumerate(at):
        glow = halo(x, y, 34)
        out.append("" if i == slow else group(glow, alive, ' opacity="0"') if i == dead else glow)
        out.append(dot(x, y, 21, "#0b1c3d") + dot(x, y, 20.5, "url(#pane)", ' stroke="url(#rim)"'))
        if i == dead:
            out.append(dot(x, y, 8.5, "none", ' stroke="#cfe7ff" stroke-opacity=".7" stroke-width="1.6" stroke-dasharray="3 3"' + appear(23, 95, T)) + dot(x, y, 8.5, "url(#azure)", ' opacity="0"' + alive))
        else:
            out.append(dot(x, y, 8.5, "url(#azure)", ' fill-opacity=".5"' if i == slow else ""))
        if i in (0, 4, 1):
            out.append(dot(x, y, 4, "#f4faff", appear(41, 93, T)))
    x, y = at[slow]
    beat = reel.play({0: "opacity:.3", 50: "opacity:1", 100: "opacity:.3"}, 3.6, "ease-in-out")
    out.append(dot(x, y, 14.5, "none", ' stroke="#cfe7ff" stroke-opacity=".7" stroke-width="1.5"' + beat) + label(x, y - 32, "Slow, still in", "middle"))
    x, y = at[dead]
    out.append(group(label(x, y + 42, "Failed", "middle"), appear(37, 94, T)))
    return "".join(out)
