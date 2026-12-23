"""The top of the page: one blue running from night to ice, and the greeting glowing on it."""

import base64
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lettering import FONT, STYLES, UPM, say, shape, width

W, H = 1200, 420
WORDS, STYLE = "Yogeshwar>hello!", "display"


def glow(x: float, y: float, size: float, layers: list[tuple[float, str, float]], small: int) -> str:
    """The light around the letters, blurred ahead of time into a small picture. A live blur would be worked out again whenever the page scrolls."""
    weight, wide, _ = STYLES[STYLE]
    face = ImageFont.truetype(str(FONT), round(size))
    face.set_variation_by_axes([wide, weight])
    mask = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(mask)
    glyphs, _ = shape(WORDS, STYLE)
    assert len(glyphs) == len(WORDS)
    for letter, (_, pen) in zip(WORDS, glyphs):
        draw.text((x + pen * size / UPM, y), letter, font=face, fill=255, anchor="ls")
    rgb, a = np.zeros((H, W, 3)), np.zeros((H, W, 1))
    for spread, colour, power in layers:
        k = np.clip(np.asarray(mask.filter(ImageFilter.GaussianBlur(spread)), dtype=float)[..., None] / 255 * power, 0, 1)
        c = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], dtype=float)
        rgb, a = c * k + rgb * (1 - k), k + a * (1 - k)
    out = np.dstack([np.where(a > 0, rgb / np.maximum(a, 1e-6), 0), a * 255]).round().astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(out, "RGBA").resize((W // small, H // small), Image.LANCZOS).save(buf, "WEBP", quality=88, alpha_quality=95, method=6)
    return f'<image width="{W}" height="{H}" preserveAspectRatio="none" href="data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'


def header(edge: float) -> tuple[str, str]:
    """Defs and drawing."""
    size = 1000 / width(WORDS, 1, STYLE)
    y = 250
    stops = [(0, "#050a14"), (.2, "#081634"), (.42, "#0d2a66"), (.62, "#1549ae"), (.79, "#2a74ec"), (.92, "#7dbcff"), (1, "#d5eaff")]
    defs = ('<linearGradient id="h-blue" gradientUnits="userSpaceOnUse" x1="120" y1="560" x2="1130" y2="-190">' + "".join(f'<stop offset="{o:g}" stop-color="{c}"/>' for o, c in stops) + "</linearGradient>"
            '<linearGradient id="h-foot" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{t:g}" stop-color="#050a14" stop-opacity="{t * t * (3 - 2 * t):.3f}"/>' for t in (k / 12 for k in range(13))) + "</linearGradient>")
    art = (f'<rect width="{W}" height="{H - 10}" fill="url(#h-blue)"/><rect y="20" width="{W}" height="{H - 20}" fill="url(#h-foot)"/>'
           + glow(edge, y, size, [(34, "#2f86ff", 1.25), (12, "#3f97ff", .9), (4, "#7dbcff", .5)], 2) + say(edge, y, WORDS, size, STYLE, "#f6fbff"))
    return defs, art
