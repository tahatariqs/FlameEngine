"""Marker resolution and the scene clock. The Luau twin is Core/Timeline.luau."""
from __future__ import annotations

import re

from .core import Diagnostic, FlameError

TIME_RE = re.compile(r"^([a-z][a-z0-9-]*?)(?:([+-])(\d+(?:\.\d+)?))?$")
EPS = 1e-9
SNAP = 1e-6


def resolve_markers(markers: list[dict]) -> dict[str, float]:
    """Absolute markers plus markers placed after others. Moving one carries its dependents along."""
    by_id = {m["id"]: m for m in markers}
    out: dict[str, float] = {}
    trail: list[str] = []

    def visit(mid: str) -> float:
        if mid in out:
            return out[mid]
        if mid in trail:
            loop = " -> ".join(trail[trail.index(mid):] + [mid])
            raise FlameError(f"Markers depend on each other in a circle: {loop}.", "marker-cycle",
                             f"markers.{mid}", "Give one of them an absolute time.")
        m = by_id[mid]
        if "time" in m:
            out[mid] = float(m["time"])
        else:
            if m["after"] not in by_id:
                raise FlameError(f"Marker '{mid}' follows '{m['after']}', which does not exist.", "unknown-marker",
                                 f"markers.{mid}.after")
            trail.append(mid)
            out[mid] = visit(m["after"]) + float(m.get("offsetSeconds", 0))
            trail.pop()
        return out[mid]

    for m in markers:
        visit(m["id"])
    return out


def time_at(expr, markers: dict[str, float], start: float, path: str) -> float:
    """A number is seconds after `start`. A string is a marker with an optional signed offset, e.g. 'hit-0.2'."""
    if isinstance(expr, (int, float)):
        return start + float(expr)
    if expr in markers:  # IDs may themselves contain '-1'
        return markers[expr]
    m = TIME_RE.match(expr)
    if not m or m.group(1) not in markers:
        raise FlameError(f"'{expr}' is not a known marker or marker offset.", "unknown-marker", path,
                         "Use seconds, 'marker', 'marker+0.2' or 'marker-0.2'. Markers: " + ", ".join(markers))
    off = float(m.group(3) or 0)
    return markers[m.group(1)] + (off if m.group(2) != "-" else -off)


RANK = {"marker": 0, "start": 1, "stop": 2, "end": 3}


def sort_events(events: list[dict]) -> list[dict]:
    """Simultaneous events: markers, then starts by priority, then stops, then ends; stable ID breaks ties."""
    return sorted(events, key=lambda e: (e["t"], RANK[e["k"]], -e.get("p", 0), e["id"]))


class Clock:
    """Fires each discrete event once.

    `begin(t)` dispatches everything due at the entry time. `advance(now)` handles (previous, now].
    A start event whose layer has already finished is reported as skipped rather than played late.
    Loops repeat the half-open range [loopStart, loopEnd) until released.
    """

    def __init__(self, events: list[dict], duration: float, loop: tuple[float, float] | None = None):
        self.events, self.duration, self.loop = events, duration, loop
        self.time, self.iteration, self.released = 0.0, 0, False
        self.seen: set[tuple[str, str, int]] = set()

    def _collect(self, lo: float, hi: float, now: float, include_lo: bool, include_hi: bool, out: list) -> None:
        for e in self.events:
            t = e["t"]
            if (t > lo or (include_lo and t == lo)) and (t < hi or (include_hi and t == hi)):
                key = (e["k"], e["id"], self.iteration)
                if key in self.seen:
                    continue
                self.seen.add(key)
                out.append((e, "skip" if e["k"] == "start" and e["x"] <= now - EPS else "fire", self.iteration))

    def begin(self, at: float = 0.0) -> list:
        out: list = []
        now = at
        if self.loop and at >= self.loop[1]:
            a, b = self.loop
            self.iteration = int((at - a) // (b - a))
            now = a + (at - a) % (b - a)
        self._collect(float("-inf"), now, now, False, True, out)
        self.time = now
        return out

    def advance(self, dt: float) -> list:
        out: list = []
        target = self.time + max(0.0, dt)
        if self.loop and not self.released:
            a, b = self.loop
            if target >= b and self.time < b:
                span = b - a
                self._collect(self.time, b, b, False, False, out)
                laps = int((target - a) // span)
                now = a + (target - a) - laps * span
                self.iteration += laps
                self._collect(a, now, now, True, True, out)
                self.time = now
                return out
        if abs(target - self.duration) < SNAP:  # frame times that add up to a hair short must not lose the last marker
            target = self.duration
        self._collect(self.time, target, target, False, True, out)
        self.time = target
        return out

    def release(self) -> None:
        self.released = True

    @property
    def done(self) -> bool:
        return self.time >= self.duration - EPS and (self.loop is None or self.released)


def check_events(events: list[dict]) -> list[Diagnostic]:
    ids = set()
    out = []
    for e in events:
        k = (e["k"], e["id"])
        if k in ids:
            out.append(Diagnostic("error", "duplicate-event", f"{k} is scheduled twice."))
        ids.add(k)
    return out
