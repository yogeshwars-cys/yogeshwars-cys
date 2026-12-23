"""The top of the page: a dim terminal pane with the greeting. It is one even colour, with no shine, and only the cursor moves."""

from drawings import rect
from lettering import say, width
from motion import reel

WHO, LINES = "Yogeshwar", ["Hello", "Welcome to my GitHub!"]
WORDS = " ".join(f"{WHO}>{line}" for line in LINES)
SIZE, LEAD = 29, 48
TOP, TALL = 48, 152          # the pane
FOOT = TOP + TALL


def header(left: float, right: float) -> str:
    x, y = left + 34, TOP + 64
    # Solid, so that the sheen of the card behind does not show through
    out = [rect(left + .5, TOP + .5, right - left - 1, TALL - 1, "#0a1530", 10, ' stroke="#2b4270"')]
    for k, line in enumerate(LINES):
        ly, a, b = y + k * LEAD, width(WHO, SIZE, "mono"), width(WHO + ">", SIZE, "mono")
        out += [say(x, ly, WHO, SIZE, "mono", "#8bbcf7"), say(x + a, ly, ">", SIZE, "mono", "#9fb6d6"), say(x + b, ly, line, SIZE, "mono", "#cfdef2")]
    end = x + width(f"{WHO}>{LINES[-1]}", SIZE, "mono")
    blink = reel.play({0: "opacity:1", 50: "opacity:0", 100: "opacity:0"}, 1.1, "step-end")
    out.append(rect(end + 6, y + (len(LINES) - 1) * LEAD - 23, 14, 29, "#7fb2ee", 0, blink))
    return "".join(out)
