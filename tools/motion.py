"""Movement for the drawings, as CSS that lives inside the picture.

Every drawing is complete without it: someone who asks their system for less motion sees the still version.
"""

import re


class Reel:
    def __init__(self) -> None:
        self.frames: dict[str, str] = {}
        self.plays: dict[str, str] = {}

    def play(self, frames: dict[float, str], seconds: float, ease: str = "linear", delay: float = 0) -> str:
        """The class attribute for a loop. Frames are percentages of the loop and what holds there."""
        body = "".join(f"{at:g}%{{{what}}}" for at, what in sorted(frames.items()))
        name = self.frames.setdefault(body, f"k{len(self.frames)}")
        rule = f"animation:{name} {seconds:g}s {ease} {delay:g}s infinite" if delay else f"animation:{name} {seconds:g}s {ease} infinite"
        return f' class="{self.plays.setdefault(rule, f"p{len(self.plays)}")}"'

    def style(self, art: str) -> str:
        """The loops that this piece of the page uses."""
        used = set(re.findall(r'class="(p\d+)"', art))
        rules = {n: r for r, n in self.plays.items() if n in used}
        names = {r.split(":")[1].split(" ")[0] for r in rules.values()}
        css = "".join(f"@keyframes {n}{{{b}}}" for b, n in self.frames.items() if n in names) + "".join(f".{n}{{{r}}}" for n, r in rules.items())
        return f"<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>" if css else ""


reel = Reel()

SOFT = "cubic-bezier(.45,0,.2,1)"


def appear(start: float, end: float, seconds: float, low: float = 0, shift: float = 0, over: float = 4) -> str:
    """Comes in at `start` percent of the loop, stays, and leaves at `end`."""
    off, on = f"opacity:{low:g}", "opacity:1"
    if shift:
        off, on = off + f";transform:translateX({shift:g}px)", on + ";transform:none"
    gone = f"opacity:{low:g}" + (";transform:none" if shift else "")
    frames = {start: off, start + over: on, end: on, end + 3: gone}
    frames.setdefault(0, off)
    frames.setdefault(100, gone)
    return reel.play(frames, seconds, SOFT)
