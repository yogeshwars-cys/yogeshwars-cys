"""Text as outlines. GitHub shows the picture inside an <img>, where web fonts cannot load, so every letter is drawn as a shape and looks the same everywhere."""

from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb

FONTS = Path(__file__).resolve().parent / "fonts"
UPM = 1000

# style -> (weight, width, tracking in thousandths of an em), as on the portfolio
STYLES = {"display": (560, 82, -20), "head": (560, 86, -14), "body": (420, 94, 0), "strong": (560, 94, 0), "figure": (540, 80, -22),
          "mono": (400, None, 0)}


def font_file(style: str) -> Path:
    return FONTS / ("JetBrainsMono.ttf" if style == "mono" else "InstrumentSans.ttf")


@lru_cache
def font(style: str) -> hb.Font:
    weight, width, _ = STYLES[style]
    face = hb.Face(hb.Blob.from_file_path(str(font_file(style))))
    assert face.upem == UPM
    f = hb.Font(face)
    f.set_variations({"wght": weight} | ({"wdth": width} if width else {}))
    return f


@lru_cache(maxsize=None)
def shape(text: str, style: str) -> tuple[list[tuple[int, float]], float]:
    """Glyphs with their pens in font units, and the full advance."""
    buf = hb.Buffer()
    buf.add_str(text.replace("\u00a0", " "))
    buf.guess_segment_properties()
    hb.shape(font(style), buf, {"kern": True, "liga": True, "lnum": True, "tnum": style == "figure"})
    pen, out, track = 0.0, [], STYLES[style][2]
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if info.codepoint == 0:
            raise ValueError(f"no glyph for a letter in {text!r}")
        out.append((info.codepoint, pen + pos.x_offset))
        pen += pos.x_advance + track
    return out, pen - track


@lru_cache(maxsize=None)
def outline(style: str, gid: int) -> tuple[tuple[int, int], str, tuple[int, int]]:
    """Where a glyph starts, its outline in steps from there, and where the pen ends. Steps make every same letter the same text, which compresses well."""
    d: list[str] = []
    pen, first, start = [0, 0], [], [0, 0]

    def step(name: str, *v: float) -> None:
        v = [round(k) for k in v]
        if name == "m" and not first:
            first.extend(v)
        else:
            d.append(name + "".join(f"{k - pen[n % 2]:+d}" for n, k in enumerate(v)))
        pen[:] = v[-2:]
        if name == "m":
            start[:] = pen

    def close() -> None:
        d.append("z")
        pen[:] = start

    pens = hb.DrawFuncs()
    pens.set_move_to_func(lambda x, y, _: step("m", x, y))
    pens.set_line_to_func(lambda x, y, _: step("l", x, y))
    pens.set_quadratic_to_func(lambda a, b, x, y, _: step("q", a, b, x, y))
    pens.set_cubic_to_func(lambda a, b, c, e, x, y, _: step("c", a, b, c, e, x, y))
    pens.set_close_path_func(lambda _: close())
    font(style).draw_glyph(gid, pens, None)
    return tuple(first), "".join(d), tuple(pen)


def width(text: str, size: float, style: str = "body") -> float:
    return shape(text, style)[1] * size / UPM


def line(text: str, style: str) -> str:
    """A whole line as one shape. A browser draws that many times faster than one shape for each letter, and it draws all of them again for every frame that moves."""
    out = []
    for gid, x in shape(text, style)[0]:
        first, d, _ = outline(style, gid)
        if d:
            out.append(f"M{first[0] + round(x)} {first[1]}{d}")
    return "".join(out)


def say(x: float, y: float, text: str, size: float, style: str = "body", fill: str = "#e6eef8", at: str = "start", extra: str = "") -> str:
    x -= {"start": 0, "middle": 0.5, "end": 1}[at] * width(text, size, style)
    s = size / UPM
    return f'<path transform="translate({x:.1f} {y:.1f})scale({s:.4f} -{s:.4f})" fill="{fill}"{extra} d="{line(text, style)}"/>'


def wrap(text: str, size: float, room: float, style: str = "body") -> list[str]:
    lines, line = [], ""
    for word in text.split(" "):
        longer = f"{line} {word}".strip()
        if line and width(longer, size, style) > room:
            lines.append(line)
            line = word
        else:
            line = longer
    return [*lines, line]


def paragraph(x: float, y: float, text: str, size: float, room: float, style: str = "body", fill: str = "#e6eef8", leading: float = 1.45) -> tuple[str, float]:
    """Lines of text from baseline y, and the baseline of the last line."""
    lines = wrap(text, size, room, style)
    # A last line of one short word looks like a mistake: pull a word down to it.
    if len(lines) > 1 and " " not in lines[-1] and " " in lines[-2]:
        head, _, word = lines[-2].rpartition(" ")
        lines[-2:] = [head, f"{word} {lines[-1]}"]
    step = size * leading
    return "".join(say(x, y + k * step, s, size, style, fill) for k, s in enumerate(lines)), y + (len(lines) - 1) * step
