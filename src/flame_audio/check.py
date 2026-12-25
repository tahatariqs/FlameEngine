"""What a careful ear would complain about, with what to do about each. Meters measure; the machine ear says what a sound is taken for.
Neither has taste: the notes say what to look at, and a person decides."""
from __future__ import annotations

import math

import numpy as np

from . import dsp, ear, library_sources, meters
from .core import Diagnostic
from .synth import RATE, cut, noise, samples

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


def timing(x: np.ndarray, ev: list[dict], ls: list[dict] = ()) -> list[Diagnostic]:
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
                there = list(dict.fromkeys(l["name"].split("/")[0] for l in ls if abs(l["at"] - e["at"]) < 0.12))
                if there:
                    out.append(note("unheard", f"{' and '.join(there[:2])} start(s) with {name} at {e['at']:.2f} s, but nobody hears it start: what is already sounding covers it.", f"s.level({there[0]!r}, 6), or let the sound before it end sooner.", severity="info"))
                else:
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
    bus, blocks = {}, {}
    for l in d["layers"]:
        if l["name"] in stems:
            blocks.setdefault(l["name"].split("/")[0], []).append(l["name"])
            bus.setdefault(l["name"].split("/")[0], []).append(BUSES[l.get("bus", "abilities")][1])
    lost, faint = [], []
    for name, parts in blocks.items():  # a block is one sound to a listener: its small parts may hide, the whole may not
        x = np.sum([stems[p] for p in parts], 0)
        if np.abs(x).max() > 1e-6:
            g = grid(x)
            live = g.sum(0) > 0.05 * g.sum(0).max()
            clear = 10 * np.log10((g / whole)[:, live].max(0) + 1e-9) >= -13
            if clear.any():
                if live.sum() >= 12 and clear.mean() < 0.15:  # it lasts a second or more and shows for a blink of it
                    faint.append(name)
                continue
        lost.append(name)
    if faint:
        out.append(note("faint", f"{', '.join(faint[:6])} can be heard for a moment only; the rest of the time other sounds cover {'it' if len(faint) == 1 else 'them'}.", f"If you want it heard: s.level({faint[0]!r}, 6), or quieten what plays over it. If not, take it out.", severity="info"))
    if lost:
        out.append(note("buried", f"Nobody can hear {', '.join(lost[:8])}{' ...' if len(lost) > 8 else ''} under the rest.", "Raise them, move them away from the louder ones, give them another pitch range, or take them out.", severity="info"))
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


def breaths(x: np.ndarray, d: dict) -> list[Diagnostic]:
    """A silence is a promise. One that nothing follows is a hole, and five of them are a broken cable."""
    out, all_ = [], sorted(moment_at(m, d) for m in d.get("moments") or [] if m.get("do") == "hush" and m.get("depth", -40) < -20)
    if len(all_) >= 4 and len(all_) > len(x) / RATE / 2.5:
        out.append(note("many-breaths", f"The whole sound drops to nothing {len(all_)} times ({', '.join(f'{t:.2f}' for t in all_)} s). It will seem to cut out.", "A silence works once or twice, before the biggest hits. A charge brings its own: hush=0 leaves it out.", severity="info"))
    for mo in d.get("moments") or []:
        if mo.get("do") != "hush":
            continue
        a = moment_at(mo, d)
        b = a + float(mo.get("seconds", 0.2))
        if a < 0.2 or b > len(x) / RATE - 0.25:
            continue
        before, after = x[samples(max(0, a - 0.4)):samples(a)], x[samples(b):samples(b + 0.9)]
        if len(before) and len(after) and meters.loudest(after) < meters.loudest(before) + 0.5:
            out.append(note("empty-breath", f"The silence at {a:.2f} s leads to nothing bigger: what follows is no louder than what came before.", "Put the hit at its end, or take the silence out (hush=0 in a charge).", f"moments.{a:.2f}", severity="info"))
    return out


def in_a_room(x: np.ndarray) -> np.ndarray:
    """The faintest room tone under it, because in dead silence the machine ear takes every short sound for a shot or a drum."""
    rng, x = np.random.default_rng(1), dsp.stereo(x)
    air = dsp.highpass(np.stack([noise(len(x), rng, -3) for _ in (0, 1)], 1), 60)
    return x + air * (0.0012 / max(air.std(), 1e-9))


def busiest(stems: dict, t: float, most: int = 2) -> list[str]:
    """Which blocks carry the second around `t`, to an ear: the deep end is felt, not recognised."""
    e: dict[str, float] = {}
    for n, x in stems.items():
        a, b = samples(max(0, t - 0.48)) if t > 0.48 else 0, samples(t + 0.48)
        if len(x) > a and np.abs(x[a:b]).max() > 1e-5:
            e[n.split("/")[0]] = e.get(n.split("/")[0], 0) + float((cut(dsp.mono(x[a:b]), "high", 350) ** 2).sum())
    return sorted(e, key=e.get, reverse=True)[:most]


def taken_for(x: np.ndarray, top: int = 5, heard: tuple | None = None) -> list[tuple[str, float, float]]:
    """(name, how sure, the second it is surest) for what the whole sound resembles most."""
    at, s = heard or ear.scores(in_a_room(x), RATE)
    names, best = ear.names(), s.max(0)
    return [(names[i], float(best[i]), float(at[s[:, i].argmax()])) for i in np.argsort(-best) if names[i] not in DULL][:top]


DULL = {"Silence", "Sound effect", "Noise", "Inside, small room", "Inside, large room or hall", "Inside, public space", "Outside, urban or manmade", "Outside, rural or natural"}


def recognised(d: dict, stems: dict, wet=lambda x: x, limit: int = 40) -> dict[str, dict]:
    """What the machine ear takes each main layer for by itself, in its place: the loudest `limit` of them."""
    src, out = library_sources().SOURCES, {}
    known = set(ear.names())
    todo = [l for l in d["layers"] if l["name"] in stems and any(a in known for a in src[l["source"]]["like"])]
    for l in sorted(todo, key=lambda l: -float(np.abs(stems[l["name"]]).max()))[:limit]:
        s = src[l["source"]]
        like = [a for a in s["like"] if a in known]
        x = stems[l["name"]]
        on = np.flatnonzero(np.abs(x).max(1) > 1e-5)
        if not len(on):
            continue
        y = wet(x[on[0]:on[-1] + 1])
        out[l["name"]] = {"want": round(float(ear.score(y, RATE, *like)), 2), "hears": [(a, round(float(b), 2)) for a, b in ear.hears(y, RATE, 12) if a not in DULL][:3]}
    return out


SNAPS = {"arc", "zap", "bolt", "fire", "crack", "thunder", "fracture", "rubble", "shatter", "drops", "clockwork", "click", "loot", "step"}


def faults(x: np.ndarray, d: dict | None = None) -> list[Diagnostic]:
    """Things that are wrong whatever the taste: broken samples, clicks, holes, a loop that ticks."""
    d, out = d or {}, []
    if not np.isfinite(x).all():
        return [note("broken", f"{int((~np.isfinite(x)).sum())} samples are not numbers.", "A processor blew up: lower its feedback, resonance or drive.", severity="error")]
    m = dsp.mono(x)
    if len(m) < samples(0.05):
        return out
    k = samples(0.004)
    bend = np.abs(np.diff(m, 2, prepend=m[-2:] if d.get("loop") else [0, 0]))
    n = len(m) // k
    level = np.sqrt((m[:n * k].reshape(n, k) ** 2).mean(1))
    clicks = []
    for i in np.flatnonzero(bend[:n * k].reshape(n, k).max(1) > 0.06):  # a real tap rings on for a while; a fault is over within a few samples
        j = i * k + int(bend[i * k:(i + 1) * k].argmax())
        near = np.r_[bend[max(0, j - 60):max(0, j - 5)], bend[j + 6:j + 61]]
        if len(near) and bend[j] > 5 * near.max():
            lone = np.partition(bend[max(0, j - 60):j + 61], -4)[-4]
            back = abs(m[min(j + 3, len(m) - 1)] - m[max(j - 4, 0)]) < 0.25 * bend[j]
            clicks.append((j / RATE, back and bend[j] > 6 * lone))  # a broken sample is gone at once, a spark rings on
    snaps = [(moment_at(l, d), moment_at(l, d) + float(l.get("seconds") or 9)) for l in d.get("layers") or [] if l.get("source") in SNAPS and not l.get("mute")]
    clicks = [c for c, lone in clicks if lone or not any(a - 0.02 < c < b + 0.3 for a, b in snaps)]  # sparks and embers are meant to snap
    if clicks:
        out.append(note("clicks", f"{len(clicks)} lone click(s), at " + ", ".join(f"{c:.2f}" for c in clicks[:5]) + " s.", "A layer starts or stops mid-wave: give it fade=(0.005, 0.02)."))
    quiet = np.array([level[i:i + 12].max() for i in range(0, max(1, n - 12), 6)]) < max(level.max() * 10 ** (-55 / 20), 1e-5)
    hush = [(moment_at(mo, d), moment_at(mo, d) + mo.get("seconds", 0.2)) for mo in d.get("moments") or [] if mo.get("do") == "hush"]
    loud = np.flatnonzero(~quiet)
    if len(loud) > 2:
        run = 0
        for i in range(loud[0], loud[-1]):
            run = run + 1 if quiet[i] else 0
            t = i * 6 * k / RATE
            if run * 6 * k / RATE > 0.12 and not quiet[i + 1] and not any(a - 0.1 < t < b + 0.3 for a, b in hush) and d.get("clip"):
                out.append(note("hole", f"Total silence just before {t + 0.05:.2f} s that no hush asked for.", "Let a bed (wind, room, ambience) run under it, or make it a s.hush() so it reads as meant.", severity="info"))
                break
    if d.get("loop"):
        jump, step = float(np.abs(x[0] - x[-1]).max()), float(np.percentile(np.abs(np.diff(m)), 99.5)) + 1e-6
        a, b = meters.loudest(x[-samples(0.4):]), meters.loudest(x[:samples(0.4)])
        if jump > 3 * step:
            out.append(note("loop-click", f"The loop jumps by {jump:.3f} where it starts over: a tick on every pass.", "Render it with loop=True, which folds the end into the start."))
        elif abs(a - b) > 4:
            out.append(note("loop-step", f"The loop's end and start differ by {abs(a - b):.0f} dB, which the ear hears as a pulse.", "Use layers with loop=True and steady gains, or a longer loop."))
    return out


def moment_at(mo: dict, d: dict) -> float:
    from .recipe import moment
    try:
        return moment(mo.get("at", 0), d.get("events") or {})
    except Exception:  # noqa: BLE001
        return -1.0


CLEAR = ("creatures", "voices", "water", "vehicles", "interface", "weapons", "destruction", "impacts")
PITCHES = ((160, 500), (500, 1200), (1200, 2800), (2800, 7000), (7000, 15000))


def _frames(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Energy between two pitches, 25 times a second."""
    y, k = cut(cut(x, "high", lo), "low", hi) ** 2, samples(0.04)
    return y[:len(y) // k * k].reshape(-1, k).sum(1)


def reads(d: dict, ls: list[dict], stems: dict, mix: np.ndarray, most: int = 8) -> list[Diagnostic]:
    """Would someone who cannot see your list of layers know what they hear? Each main sound is played to the machine ear alone and
    again inside the mix; if it is lost in between, this says what covers it and where."""
    src, known, out = library_sources().SOURCES, set(ear.names()), []
    blocks: dict[str, list[dict]] = {}
    for l in ls:
        if l["name"] in stems and l["bus"] in CLEAR:
            blocks.setdefault(l["name"].split("/")[0], []).append(l)

    def rank(b):
        return (-CLEAR.index(b[0]["bus"]) // 2, max(meters.loudest(stems[l["name"]]) for l in b))
    for name, b in sorted(blocks.items(), key=lambda kv: rank(kv[1]), reverse=True)[:most]:
        lead = max(b, key=lambda l: len([a for a in src[l["source"]]["like"] if a in known]) and meters.loudest(stems[l["name"]]) + (8 if l["bus"] in ("creatures", "voices", "water") else 0))
        like = [a for a in src[lead["source"]]["like"] if a in known][:4]
        if not like:
            continue
        i = samples(max(0, lead["at"])) if lead["at"] > 0 else 0
        j = min(len(mix), i + samples(min(max(lead["seconds"], 0.98), 2.4)))
        if j - i < samples(0.5):
            continue
        x = np.sum([stems[l["name"]] for l in b], 0)[i:j]
        one, all_ = float(ear.score(x + 1e-9, RATE, *like)), float(ear.score(mix[i:j], RATE, *like))
        if one < 0.35 or all_ > 0.3 * one:
            continue
        mine, rest = dsp.mono(x), dsp.mono(mix[i:j]) - dsp.mono(x)
        own = [_frames(mine, *b_) for b_ in PITCHES]
        there = own / np.maximum([_frames(rest, *b_) for b_ in PITCHES], 1e-12) > 0.8
        loud = np.sum(own, 0) > 0.02 * np.sum(own, 0).max()
        if there.any(0)[loud].mean() > 0.4:  # it does stand clear in its own pitches; the machine ear is only busy with the louder thing
            continue
        best, share = (0.0, "", (0, 0)), np.sum(own, 1) / max(np.sum(own), 1e-12)
        for other, o in stems.items():
            if other.split("/")[0] == name or not np.abs(o[i:j]).max() > 1e-6:
                continue
            y = dsp.mono(o[i:j])
            for (lo, hi), part, e in zip(PITCHES, share, own):
                over = float(_frames(y, lo, hi).sum() / max(e.sum(), 1e-12)) * part
                if part > 0.15 and over > best[0]:
                    best = (over, other, (lo, hi))
        if best[0] > 0.2:
            big = next((moment_at(m, d) for m in d.get("moments") or [] if m.get("do") == "climax"), -9)
            leads = any(l["name"].split("/")[0] == best[1].split("/")[0] and abs(l["at"] - big) < 0.06 for l in ls)  # the climax gives way to nobody
            how = f"Start '{name}' about 0.3 s after it, where it can be heard, or leave it out: that one is the climax." if leads else f"s.level(\"{best[1].split('/')[0]}\", -4), or start one of them 0.3 s later, or raise '{name}'."
            out.append(note("masked", f"'{name}' is clearly {like[0].lower()} by itself ({one:.2f}) but gets lost in the mix ({all_:.2f}): '{best[1]}' covers it between {best[2][0]} and {best[2][1]} Hz, {i / RATE:.1f} to {j / RATE:.1f} s.",
                            how, f"layers.{lead['name']}", severity="info"))
    return out


STRAYS = (  # what a pile of layers turns into, which groups or sources would explain it, where it comes from, what to do
    ("rain", ("Rain", "Rain on surface", "Raindrop"), {"water", "weather", "fire", "recordings"}, (1500, 12000),
     "Too many small pieces at once stop being pieces. Keep one shower of debris at a time, make it fewer and bigger, or use s.boulders."),
    ("running water", ("Water", "Pour", "Stream", "Liquid", "Trickle, dribble", "Waterfall", "Splash, splatter", "Slosh", "Gurgling", "Fill (with liquid)"), {"water", "weather", "recordings"}, (400, 9000),
     "Many soft notes sliding at once are a tap running. Fewer of them, a harder material, or a steadier pitch."),
    ("traffic", ("Vehicle", "Rail transport", "Train", "Truck", "Motorcycle", "Aircraft", "Helicopter"), {"machines", "recordings"}, (50, 500),
     "A long even rumble is a lorry. Lower it, shorten it, or give it a shape: gain=[[0, -6], [1, -16]]."),
    ("typing", ("Typing", "Computer keyboard", "Typewriter"), {"interface", "click", "clockwork", "recordings"}, (1200, 12000),
     "Single dry knocks are keys. Put weight under each (s.boulders does), or let them ring and bounce."),
    ("a telephone or an alarm", ("Telephone", "Telephone bell ringing", "Ringtone", "Alarm", "Alarm clock", "Beep, bleep"), {"interface", "recordings"}, (600, 9000),
     "One pure steady note is a ringtone. Bend it, give it neighbours, or make it a real material."),
    ("people talking", ("Speech",), {"people", "creatures", "recordings"}, (200, 3500),
     "Something moves like a mouth. Slow its movement down or brighten it."),
)


def strays(d: dict, ls: list[dict], stems: dict, mix: np.ndarray, heard: tuple | None = None) -> list[Diagnostic]:
    """What the whole mix is taken for although nothing in it is meant to be that: when, and which layers do it."""
    if len(mix) < samples(1.5):
        return []
    at, s = heard or ear.scores(mix, RATE)
    names, src, out, said = ear.names(), library_sources().SOURCES, [], []
    there = {k for l in ls if not l.get("mute") for k in (l["source"], src.get(l["source"], {}).get("group", ""))}
    there |= {"water"} if any((l.get("params") or {}).get(k) == "water" for l in ls for k in ("mood", "material")) else set()
    for what, labels, fine, (lo, hi), fix in STRAYS:
        if there & fine:
            continue
        hot = s[:, [names.index(n) for n in labels if n in names]].max(1)
        run = best = 0
        for i, h in enumerate(hot):
            run = run + 1 if h > 0.4 else 0
            if run > best:
                best, end = run, i
        if best < 2:
            if hot.max() < 0.7:
                continue
            best, end = 1, int(hot.argmax())
        a, b = max(0.0, at[end - best + 1] - 0.48), min(len(mix) / RATE, at[end] + 0.48)
        i, j, e = samples(a), samples(b), {}
        for n, x in stems.items():
            if len(x) > i and np.abs(x[i:j]).max() > 1e-5:
                k = n.split("/")[0]
                e[k] = e.get(k, 0) + float((cut(cut(dsp.mono(x[i:j]), "high", lo), "low", hi) ** 2).sum())
        total = sum(e.values()) or 1
        top = [n for n in sorted(e, key=e.get, reverse=True) if e[n] > 0.08 * total][:4]
        if top and any(top[0] in q for q in said):  # rain and running water from the same place are one complaint
            continue
        said.append(top)
        out.append(note("stray", f"From {a:.1f} to {b:.1f} s it is taken for {what} ({hot.max():.2f}), and nothing here is meant to be {what}. It comes from {', '.join(top)}.", fix, f"layers.{top[0]}" if top else "", severity="info"))
    return out


def growth(d: dict, ls: list[dict], stems: dict) -> list[Diagnostic]:
    """A charge that does not grow is a hum."""
    out = []
    for l in ls:
        climbs = l["source"] == "charge" or l["source"] == "throb" and isinstance(q := l["params"].get("rate"), list) and q[-1][1] > 1.3 * q[0][1]
        if climbs and l["seconds"] > 0.8 and l["name"] in stems:
            i, k = samples(max(l["at"], 0)) if l["at"] > 0 else 0, samples(l["seconds"] / 3)
            x = stems[l["name"]]
            a, b = x[i:i + k], x[i + 2 * k:i + 3 * k]
            if len(b) > 4000 and np.abs(a).max() > 1e-6 and meters.loudest(b) - meters.loudest(a) < 3 and meters.centroid(b) < 1.25 * meters.centroid(a):
                out.append(note("no-build", f"'{l['name']}' gathers power but its last third is no louder or brighter than its first.", "Let gain climb, [[0, -14], [seconds, 0]], or raise power or turn.", f"layers.{l['name']}"))
    return out


def alike(takes: list[np.ndarray]) -> list[Diagnostic]:
    """Variations that are not varied."""
    if len(takes) < 2:
        return []
    def shape(x):
        m = dsp.mono(x)
        k = max(1, len(m) // 200)
        g = np.stack([np.log(np.add.reduceat(cut(cut(m, "high", a), "low", b) ** 2, np.arange(0, len(m), k))[:200] + 1e-7) for a, b in RANGES[1:]])
        return g - g.mean()
    s = [shape(t) for t in takes]
    n = min(x.shape[1] for x in s)
    near = [float(np.corrcoef(a[:, :n].ravel(), b[:, :n].ravel())[0, 1]) for i, a in enumerate(s) for b in s[i + 1:]]
    if min(near) > 0.995:
        return [note("same-takes", f"The takes are all but identical (likeness {min(near):.3f}).", "Ask for more difference (audio render --amount 1, or \"amount\": 1 for this sound in sounds/game.json), or keep one: \"takes\": 1.")]
    return []
