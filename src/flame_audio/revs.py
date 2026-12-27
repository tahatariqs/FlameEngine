"""A real engine that can be driven. The shelf has two big engines and the exhaust of a third revving up and falling back, and how fast each was turning at every
moment. To play any speed, small pieces of a few turns are taken from where the engine really turned that fast, bent the last few percent,
and laid over each other so that every stroke runs on into the next. So a V10 that was recorded for five seconds can be driven all day."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from .core import Problem
from .recordings import SHELF, shelf
from .sources import source
from .synth import RATE, curve

UNEVEN = 0.006
STEP = 960  # samples between two speeds in shelf.json


@lru_cache(4)
def _engine(of: str) -> tuple[list[dict], np.ndarray]:
    """Its stretches, and every place a piece could start: stretch, sample, speed, pulling, cycles behind it, cycles left."""
    from .files import read
    x, runs, starts = read(SHELF / f"engine-{of}.flac", mono=True)[0], [], []
    for i, t in enumerate(shelf()[f"engine-{of}"]["takes"]):
        y = x[t["at"]:t["at"] + t["n"]]
        speed = np.interp(np.arange(len(y)), np.arange(len(t["speed"])) * STEP, t["speed"])
        turned = np.cumsum(speed) / RATE
        runs.append({"x": y, "speed": speed, "turned": turned})
        p = np.arange(0, len(y), 240)
        starts.append(np.stack([np.full(len(p), i), p, speed[p], np.full(len(p), t["pull"]), turned[p], turned[-1] - turned[p]], 1))
    return runs, np.concatenate(starts)


@source("machines", "a real engine at any speed, from recordings of one: v8 screams, v10 howls, pipe is only the exhaust of a twelve, for under them. load=1 is the foot down, 0 off the gas", ("Engine", "Vehicle", "Car", "Race car, auto racing", "Accelerating, revving, vroom", "Motor vehicle (road)", "Medium engine (mid frequency)", "Idling", "Engine starting", "Car passing by"), 3.0, True,
        of=["v8", "v10", "pipe"], rpm=(500, 12000), load=(0, 1))
def revs(n, rng, of="v10", rpm=3000, load=0.8):
    if f"engine-{of}" not in shelf():
        raise Problem(f"There is no engine '{of}' on the shelf.", "no-file", fix="It has v8, v10 and pipe.")
    want, foot = curve(rpm, n) / 120, curve(load, n)
    spectrum = np.zeros(n // 2 + 1, complex)  # no engine turns perfectly evenly: a hair faster and slower, 1 to 12 times a second. A loop still closes
    k = np.arange(max(1, int(n / RATE)), min(len(spectrum), int(12 * n / RATE) + 2))
    spectrum[k] = np.exp(2j * np.pi * rng.random(len(k))) / np.sqrt(k)
    uneven = np.fft.irfft(spectrum, n)
    want = want * (1 + UNEVEN * uneven / max(float(np.std(uneven)), 1e-12))
    if of == "v10" and want.min() < 18:  # it was never recorded idling. The other one was: turning faster it has as many strokes a second
        up = np.clip((want - 14) / 4, 0, 1)
        slow = _drive(n, rng, "v8", want * 1.25, foot)
        if up.max() == 0:
            return slow
        return _drive(n, rng, of, np.maximum(want, 14), foot) * np.sin(up * np.pi / 2) + slow * np.cos(up * np.pi / 2)
    return _drive(n, rng, of, want, foot)


def _drive(n, rng, of, want, foot):
    runs, C = _engine(of)
    phase = np.cumsum(want) / RATE
    out, weight, used = np.zeros(n + RATE), np.zeros(n + RATE), np.full(len(C), -1e9)
    t, last = 0, None

    def piece(run, start, turns):
        """What this stretch sounds like from `start` on, bent so that it turns exactly as asked."""
        return np.interp(np.interp(run["turned"][start] + turns, run["turned"], np.arange(len(run["x"]))), np.arange(len(run["x"])), run["x"])
    while t < n - 2:
        size = int(np.clip(3 / want[t], 0.15, 0.3) * RATE)  # shorter ones are joined so often that the joins hum
        half, end = size // 2, min(n - 1, t + size)
        turns = phase[t:end] - phase[t]
        cost = 30 * np.abs(np.log(C[:, 2] / want[t])) + 1.5 * (C[:, 3] != (foot[t] > 0.4)) + 1e3 * (C[:, 5] < turns[-1] + 0.6) + 1e3 * (C[:, 4] < 0.6)
        cost += 0.6 * rng.random(len(C)) + 2.5 * np.exp((used - t) / (0.5 * RATE))  # not the same few strokes again and again: that is a buzz
        if last is not None:
            cost -= 3.0 * ((C[:, 0] == last[0]) & (np.abs(C[:, 1] - last[1]) < 400))  # going on where it was is best
        i, start = C[int(cost.argmin()), :2].astype(int)
        used[(C[:, 0] == i) & (np.abs(C[:, 1] - start) < 0.4 * size)] = t
        run = runs[i]
        if last is not None:  # turn it until it runs on from what is there
            m = min(half, end - t)
            before = out[t:t + m] / np.maximum(weight[t:t + m], 0.05)

            def fits(q, by):
                y, z = piece(run, q, turns[:m:by]), before[::by]
                return (y * z).sum() / np.sqrt((y * y).sum() * (z * z).sum() + 1e-9)
            reach = int(0.5 * RATE / run["speed"][start])
            near = max(range(max(0, start - reach), min(len(run["x"]) - 1, start + reach), 12), key=lambda q: fits(q, 6))
            start = max(range(max(0, near - 10), min(len(run["x"]) - 1, near + 11), 2), key=lambda q: fits(q, 2))
        y, w = piece(run, start, turns), np.hanning(size)[:end - t]
        if last is None:
            w[:half] = 1
        out[t:end] += y * w
        weight[t:end] += w
        last = i, np.interp(run["turned"][start] + phase[min(t + half, n - 1)] - phase[t], run["turned"], np.arange(len(run["x"])))
        t += half
    return out[:n] / np.maximum(weight[:n], 0.2) / 0.5
