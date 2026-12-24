"""What a careful ear would complain about, with what to do about each. Meters measure; the machine ear says what a sound is taken for.
Neither has taste: the notes say what to look at, and a person decides."""
from __future__ import annotations

import math

import numpy as np

from . import dsp, ear, library_sources, meters
from .core import Diagnostic
from .synth import RATE, cut, samples

RANGES = ((20, 60), (60, 160), (160, 500), (500, 2000), (2000, 6000), (6000, 18000))


def note(code, message, fix, path="", severity="warning"):
    return Diagnostic(severity, code, message, path, fix)


def phone(x: np.ndarray) -> float:
    """How many dB quieter this gets on a phone speaker, which plays next to nothing under 300 Hz."""
    return meters.loudest(cut(cut(dsp.mono(x), "high", 330, 0.707), "high", 330, 0.707)) - meters.loudest(dsp.mono(x))


def sound(x: np.ndarray, d: dict | None = None) -> list[Diagnostic]:
    """Notes about a finished sound, whoever made it."""
    r, out = meters.report(x), []
    if r["loudness"] <= meters.SILENT:
        return [note("silent", "There is nothing to hear.", "Check that the layers start inside the sound and are not muted.", severity="error")]
    b, top = r["bands"], r["truePeak"]
    if top > -0.1:
        out.append(note("clipping", f"Peaks reach {top:+.1f} dB and will crackle on some players.", "Lower it, or let Flame master it (limit to -1 dB)."))
    if r["offset"] > 0.01:
        out.append(note("offset", "The wave does not sit around zero, which clicks at the start and end.", "Add {\"fx\": \"highpass\", \"hz\": 25}."))
    low = 10 * math.log10(10 ** (b["sub"] / 10) + 10 ** (b["bass"] / 10))
    high = 10 * math.log10(10 ** (b["presence"] / 10) + 10 ** (b["air"] / 10))
    seconds = r["seconds"]
    if low > -0.35:
        out.append(note("boomy", "Nearly all of it is bass: on big speakers a blur, on small ones nothing.", "Turn rumble, sub and boom layers down 4 to 6 dB, or give them company from 300 Hz up: a crack, debris, a strike."))
    if b["low mids"] > -2.5 and high < -14:
        out.append(note("muddy", "The low middle (160 to 500 Hz) covers everything, as if heard through a wall.", "Cut it on beds and tails: {\"fx\": \"eq\", \"hz\": 300, \"gain\": -5}, or brighten the sound that matters."))
    if high < -26 and low > -20 and seconds > 0.3:
        out.append(note("dull", "There is almost nothing above 2 kHz, so it has no edge.", "Add a crack, sparkle or spray layer, or s.feel(name, brighter=0.5)."))
    if b["presence"] > -2.5 and low < -14 and seconds > 0.3:
        out.append(note("harsh", "Most of it sits at 2 to 6 kHz, where ears tire and hurt first.", "Cut there: {\"fx\": \"eq\", \"hz\": 3500, \"gain\": -4}, and add body underneath."))
    if r["together"] < -0.15:
        out.append(note("phase", "Left and right fight each other: on a phone, where they are added, parts vanish.", "Lower the master width, or a layer's width."))
    if abs(r["leftRight"]) > 6:
        out.append(note("lopsided", f"One side is {abs(r['leftRight']):.0f} dB louder.", "Pan the big layers nearer the middle."))
    if (p := phone(x)) < -11:
        out.append(note("phone", f"On a phone it loses {-p:.0f} dB: the weight is all below what a phone can play.", "Raise master phones to 1, or add a body between 300 Hz and 2 kHz."))
    if seconds > 2.5 and r["range"] < 5.5 and not (d or {}).get("loop") and len({l.get("bus") for l in (d or {"layers": []})["layers"]} - {"ambience"}) > 0:
        out.append(note("flat", f"It is equally loud all the way (it moves by {r['range']:.0f} dB), so nothing feels big.", "Lower what plays between the hits, end tails sooner, and put s.hush(hit - 0.2, 0.2) in front of the biggest one."))
    end = x[-samples(0.03):]
    if not (d or {}).get("loop") and seconds > 0.2 and len(end) and 20 * math.log10(max(float(np.sqrt((end ** 2).mean())), 1e-9)) > 20 * math.log10(max(float(np.sqrt((x ** 2).mean())), 1e-9)) - 14:
        out.append(note("chopped", "It stops while it is still sounding.", "Make it longer, or fade the last layer."))
    return out


def timing(x: np.ndarray, ev: list[dict]) -> list[Diagnostic]:
    """Does something sound when something is seen? `ev` comes from watching the clip."""
    out, hits = [], meters.hits(x, 4.0, 0.06)
    for e in ev:
        if e["kind"] not in ("flash", "burst", "marker") or e.get("force", 0) < 0.3 or e["at"] > len(x) / RATE - 0.1:
            continue
        name = f"'{e['name']}'" if e.get("name") else {"flash": "a flash", "burst": "a burst of movement"}[e["kind"]]
        near = sorted(((h - e["at"], g) for h, g in hits), key=lambda h: abs(h[0]))
        if not near or abs(near[0][0]) > 0.3:
            a, b = samples(max(0, e["at"] - 0.35)), samples(e["at"] + 0.02)
            before, after = meters.loudest(x[a:b]) if b - a > 200 else -70, meters.loudest(x[b:b + samples(0.35)])
            if after < before + 1.5 and e["kind"] != "marker":
                out.append(note("unheard", f"There is {name} at {e['at']:.2f} s and nothing new to hear.", "Put a sound there, or decide that it should be quiet.", severity="info"))
        elif 0.07 < abs(near[0][0]) and e["kind"] == "flash" and e.get("force", 0) > 0.5:
            t = near[0][0]
            out.append(note("off-time", f"{name[0].upper() + name[1:]} at {e['at']:.2f} s is heard {abs(t) * 1000:.0f} ms {'late' if t > 0 else 'early'}.", f"Move that sound by {-t:+.2f} s. Within 40 ms, eye and ear agree.", severity="info"))
    return out


def layers(d: dict, stems: dict, mix: np.ndarray) -> list[Diagnostic]:
    """Layers nobody can hear, one layer that hides the rest, and the same take used again and again."""
    out, n = [], len(mix)
    from .recipe import BUSES
    total = np.sum(list(stems.values()), 0) if stems else mix

    def grid(x):
        m, h = dsp.mono(x), samples(0.1)
        k = n // h
        return np.stack([(cut(cut(m, "high", a), "low", b)[:k * h] ** 2).reshape(k, h).mean(1) for a, b in RANGES])
    whole = grid(total) + 1e-12
    share = {}
    for name, x in stems.items():
        if not np.abs(x).max() > 1e-6:
            share[name] = -90.0
            continue
        g = grid(x)
        live = g.sum(0) > 0.05 * g.sum(0).max()
        share[name] = float(10 * np.log10((g / whole)[:, live].max() + 1e-9))
    bus = {l["name"]: l.get("bus", "abilities") for l in d["layers"]}
    lost = [k for k, v in share.items() if v < -13 and BUSES[bus[k]][1] > 1]
    if lost:
        out.append(note("buried", f"{len(lost)} layer(s) cannot be heard under the rest: " + ", ".join(lost[:8]) + (" ..." if len(lost) > 8 else ""), "Raise them, move them away from the louder ones, give them another pitch range, or take them out.", severity="info"))
    seen: dict = {}
    for l in d["layers"]:
        if l.get("seed") is not None:
            seen.setdefault((l["source"], l["seed"], str(l.get("params"))), []).append(l["name"])
    for same in seen.values():
        if len(same) > 2:
            out.append(note("copies", f"{', '.join(same[:4])} are the same take, and ears notice repeats.", "Leave seed out and Flame gives each its own."))
    return out


def contrast(x: np.ndarray, events: dict) -> list[Diagnostic]:
    """Does each named moment stand out from what came just before it?"""
    out = []
    for name, at in events.items():
        if 0.5 < at < len(x) / RATE - 0.2 and any(w in name.lower() for w in ("hit", "impact", "strike", "slam", "blast", "burst", "explo", "bite", "land", "breach", "smash", "crash", "drop", "release")):
            a, b = x[samples(at - 0.42):samples(at - 0.02)], x[samples(at):samples(at + 0.4)]
            rise = meters.loudest(b) - meters.loudest(a)
            if rise < 5:
                out.append(note("weak-hit", f"'{name}' at {at:.2f} s is only {max(rise, 0):.0f} dB louder than the moment before it.", f"Make room: s.hush({name} - 0.18, 0.18), lower what leads up to it, or make the hit bigger.", f"events.{name}"))
    return out


def taken_for(x: np.ndarray, top: int = 5) -> list[tuple[str, float]]:
    return ear.hears(x, RATE, top)


def recognised(d: dict, stems: dict, wet=lambda x: x, limit: int = 40) -> dict[str, dict]:
    """What the machine ear takes each main layer for by itself, in its place."""
    src, out = library_sources().SOURCES, {}
    known = set(ear.names())
    for l in d["layers"][:limit]:
        s = src[l["source"]]
        like = [a for a in s["like"] if a in known]
        if l["name"] not in stems or not like:
            continue
        x = stems[l["name"]]
        on = np.flatnonzero(np.abs(x).max(1) > 1e-5)
        if not len(on):
            continue
        y = wet(x[on[0]:on[-1] + 1])
        out[l["name"]] = {"want": round(float(ear.score(y, RATE, *like)), 2), "hears": [(a, round(float(b), 2)) for a, b in ear.hears(y, RATE, 3)]}
    return out
