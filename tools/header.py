"""The top of the page: a dim terminal pane with the greeting, in the same glass as the drawings of the projects."""

import base64
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from drawings import pane
from lettering import STYLES, font_file, say, width

WHO, LINES = "Yogeshwar", ["Hello", "Welcome to my GitHub!"]
WORDS = " ".join(f"{WHO}>{line}" for line in LINES)
SIZE, LEAD = 29, 48
TOP, TALL = 48, 152          # the pane
FOOT = TOP + TALL


def glow(x: float, y: float, w: int, h: int, at: list[tuple[float, float, str]], spread: float, colour: str, power: float) -> str:
    """Faint light around the letters, blurred ahead of time into a small picture."""
    face = ImageFont.truetype(str(font_file("mono")), SIZE)
    face.set_variation_by_axes([STYLES["mono"][0]])
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    for tx, ty, words in at:
        draw.text((tx - x, ty - y), words, font=face, fill=255, anchor="ls")
    a = np.asarray(mask.filter(ImageFilter.GaussianBlur(spread)), dtype=float) * power
    rgb = np.full((h, w, 3), [int(colour[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
    buf = io.BytesIO()
    Image.fromarray(np.dstack([rgb, a.clip(0, 255)]).round().astype(np.uint8), "RGBA").resize((w // 2, h // 2), Image.LANCZOS).save(buf, "WEBP", quality=80, alpha_quality=90, method=6)
    return f'<image x="{x:g}" y="{y:g}" width="{w}" height="{h}" href="data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'


def header(left: float, right: float) -> str:
    x, y = left + 34, TOP + 64
    out = [f'<rect x="{left:g}" y="{TOP}" width="{right - left:g}" height="{TALL}" rx="10" fill="#040a18" fill-opacity=".5"/>', pane(left, TOP, right - left, TALL)]
    out.append(glow(left + 4, TOP + 4, 760, TALL - 8, [(x, y + k * LEAD, f"{WHO}>{line}") for k, line in enumerate(LINES)], 9, "#2f7df6", 1.1))
    for k, line in enumerate(LINES):
        ly, a, b = y + k * LEAD, width(WHO, SIZE, "mono"), width(WHO + ">", SIZE, "mono")
        out += [say(x, ly, WHO, SIZE, "mono", "#8bbcf7"), say(x + a, ly, ">", SIZE, "mono", "#9fb6d6"), say(x + b, ly, line, SIZE, "mono", "#cfdef2")]
    end = x + width(f"{WHO}>{LINES[-1]}", SIZE, "mono")
    out.append(f'<rect x="{end + 6:.1f}" y="{y + (len(LINES) - 1) * LEAD - 23:g}" width="14" height="29" fill="#8cc4ff" fill-opacity=".75"/>')
    return "".join(out)
