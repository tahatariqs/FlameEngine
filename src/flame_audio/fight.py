"""Sound for a fight, hung on what really happens in it. Flame Motion writes the moments of a film next to it (moments.json): every blow,
step, slide, swing and fall with its second, its force, its speed and where the camera sees it. `score(sound, moments)` gives each one the
sound of what it is made of. Moments written by hand work the same: {"kind": "hit", "t": 1.2, "power": 1.4}.

What makes it read as a fight and not as a list of noises: swings are as fast and as bright as the thing that swings really is, small things step
back when a big one lands, two alike never sound the same, and what is far from the camera is quieter and duller."""
from __future__ import annotations

import json
from pathlib import Path

from .core import FlameError

QUIET = 0.3  # what is weaker than this nobody hears in a fight
FLOOR = {"carpet": "wood", "tiles": "stone", "gravel": "gravel", "water": "water", "leaves": "leaves"}  # words a set may use for what Flame Audio calls something else


def _made(m: dict, otherwise: str) -> str:
    from .sources import MATERIALS
    w = m.get("made") or otherwise
    return w if w in MATERIALS else FLOOR.get(w, otherwise if otherwise in MATERIALS else "wood")


PLACES = {  # where a fight of Flame Motion stands: (the air of it, the room it rings in, what the floor is made of)
    "forest": ("night-forest", "forest", "dirt"), "train": ("train", "tight", "wood"), "corridor": ("room", "corridor", "stone"), "dojo": ("room", "hall", "wood"), "street": ("city", "outdoor", "concrete"), "rooftop": ("city", "outdoor", "concrete")}


def script(sid: str, title: str | None, seconds: float, clip: str, effect: str | None, moments: Path, called: str, about: str | None = None) -> str:
    """The whole sound of a fight as a first script: the air of the place, and everything that happens."""
    d = load(moments)
    air, space, ground = PLACES.get(d.get("place") or "", (None, "outdoor", "stone"))
    more = "".join(f", {k}={v!r}" for k, v in (("clip", clip), ("effect", effect), ("about", about)) if v)
    return f'''"""{title or sid.replace("-", " ").capitalize()}. Run `flame audio make {sid}` after every change."""
from flame_audio import Sound

s = Sound({sid!r}, {round(seconds, 3)}{more}, space="{space}")

# 1. The place, quiet, under everything.
{f's.ambience("{air}", gain=-7)' if air else "s.wind(0, speed=0.8, gain=-6)"}

# 2. The fight: every swing, step, blow, fall, flame and thread at its second, as hard and as far away as it is in the film.
s.fight({called!r}, ground="{ground}")

# 3. Your own on top, only where something big has no weight yet. flame audio blocks lists everything there is.

s.save()
'''


def load(where) -> dict:
    """A moments.json, or a list of moments."""
    if isinstance(where, (list, tuple)):
        return {"moments": list(where), "cuts": []}
    p = Path(where)
    if not p.is_file():
        raise FlameError(f"There are no moments at {p}.", "no-moments", fix="flame motion makes them together with the film of a fight, as <film>.moments.json.")
    d = json.loads(p.read_text("utf-8"))
    return d if isinstance(d, dict) else {"moments": d, "cuts": []}


def _level(m: dict) -> float:
    """Quieter with distance: nothing off within 9 studs, 5 dB less at 30, never more than 9."""
    return -min(9.0, max(0.0, (m.get("far", 9.0) - 9.0) * 0.24))


def _side(m: dict) -> float:
    return round(max(-0.7, min(0.7, m.get("pan", 0.0) * 0.7)), 2)


def _pick(sw: list[dict], gap: float = 0.09) -> list[dict]:
    """Of swings on top of each other only the one that leads, or a fight becomes one long wind."""
    out: list[dict] = []
    loud = lambda m: m["power"] + (0.8 if m.get("with") == "blade" else 0) + (0.7 if m.get("blow") else 0)
    for m in sorted(sw, key=lambda m: -loud(m)):
        if loud(m) >= 1.4 and all(abs(m["peak"] - q["peak"]) > gap for q in out):
            out.append(m)
    return sorted(out, key=lambda m: m["peak"])


def _apart(ms: list[dict], kind: str, gap: float, most: int) -> list[dict]:
    """Of many alike at almost the same time a few, the strongest first: twenty threads at once are one sweep, not twenty."""
    out: list[dict] = []
    for m in sorted((m for m in ms if m["kind"] == kind), key=lambda m: (-m.get("power", 1.0), m["t"])):
        if len(out) < most and all(abs(m["t"] - q["t"]) >= gap for q in out):
            out.append(m)
    return out


def score(s, moments, ground: str = "wood", start: float = 0.0, gain: float = 0.0, steps: bool = True, swings: bool = True, hush: int = 2, only=None) -> dict:
    """Puts a sound on every moment that can be heard. Returns how many of each kind got one. `ground` = what they walk and fall on where the
    set does not say; `hush` = before how many of the hardest blows everything holds its breath."""
    ms = [m for m in load(moments)["moments"] if only is None or m["kind"] in only]
    got: dict[str, int] = {}
    hard = [m for m in ms if m["kind"] in ("hit", "blocked", "clash", "wall", "stab", "stuck", "throw") or m["kind"] in ("land", "fall") and m["power"] > 1.2]
    near = lambda t, d: any(abs(q["t"] - t) < d for q in hard)

    def tell(kind):
        got[kind] = got.get(kind, 0) + 1

    for m in _pick([m for m in ms if m["kind"] == "swing"]) if swings else []:
        t, v, p = m["peak"] + start, m["speed"], m["power"]
        k = {"gain": gain + _level(m) - 1.5, "pan": _side(m)}
        if m.get("with") == "blade":
            s.whoosh(t, size=1.6 + 0.5 * p, speed=min(4.5, 1.2 + v / 60), seconds=max(0.16, min(0.5, m["until"] - m["t"] + 0.1)), edge=min(0.75, 0.2 + v / 320), name="blade-air", **k)
            if m.get("burning"):  # the fire is torn along: it swells with the blade and roars after it
                b, a, L = min(1.6, m["burning"]), max(0.02, t - max(0.0, m["t"] + start - 0.05)), m["until"] - m["t"] + 0.55
                g = k["gain"] + 1.5 * b
                s.layer(s._name("fire-swing"), "fire", t - a, L, [[0, g - 26], [a, g - 1], [a + 0.12, g - 3], [L, g - 24]], k["pan"], "the fire roars along with the blade", size=1.6 + 1.2 * p, crackle=0.25, rough=0.7, fade=(0.01, 0.2), bus="weapons")
                s.layer(s._name("fire-push"), "boom", t - 0.02, 0.6, g - 9, k["pan"], "air that catches fire", size=0.9 + 0.8 * p, hard=0.15, bright=0.35, bus="weapons")
        else:
            s.whoosh(t, size=0.75 if "hand" in m["with"] else 1.25, speed=min(4.0, 1.4 + v / 34), seconds=0.2 if "hand" in m["with"] else 0.26, edge=0.15, name="limb-air", **{**k, "gain": k["gain"] - 3.5 + 1.5 * min(p, 2)})
        tell("swing")
    few = {id(m) for kind, gap, most in (("string", 0.09, 14), ("snap", 0.05, 16), ("fuse", 0.10, 8)) for m in _apart(ms, kind, gap, most)}
    both: list[dict] = []  # two feet that slide together are one slide: two bright scrapes at once bang like a shot
    for m in sorted((m for m in ms if m["kind"] == "slide"), key=lambda m: -m.get("power", 1.0)):
        if all(abs(m["t"] - q["t"]) >= 0.12 for q in both):
            both.append(m)
    few |= {id(m) for m in both}
    top: list[dict] = []
    for m in sorted((m for m in ms if m["kind"] in ("hit", "wall", "clash", "blocked", "stomp") and m["power"] >= 1.5), key=lambda m: (-m["power"] - (0.5 if m["kind"] == "wall" else 0))):
        if len(top) < hush and all(abs(m["t"] - q["t"]) > 3 for q in top) and m["t"] + start > 0.6:
            top.append(m)
            s.hush(round(m["t"] + start - 0.17, 3), 0.15, -24)
    foot = 0
    for m in ms:
        t, p, kind = m["t"] + start, m.get("power", 1.0), m["kind"]
        g, pan, floor = gain + _level(m), _side(m), _made(m, ground)
        soft = m.get("made") in ("carpet", "cloth", "grass", "snow", "sand", "leaves", "mud", "dirt")
        if t >= s.seconds - 0.05 or p < QUIET * (0.8 if kind == "step" else 1):
            continue
        if kind in ("hit", "slap", "press"):
            if p < 0.6:  # a hand that wipes a blow aside: skin and sleeve, no weight
                s.punch(t, power=0.55 + p * 0.4, size=0.7, gain=g - 5, pan=pan, name="slap")
            elif m.get("blow") in ("cut", "thrust"):
                s.slash(t, size=1.1 + 0.35 * p, into="flesh", gain=g - 1, pan=pan, name="cut")
            else:
                s.punch(t, power=min(2.5, 0.5 + p * 0.9), size=0.9 + 0.3 * p, gain=g + min(2.0, p) - 1, pan=pan, name="blow")
        elif kind == "blocked":
            s.punch(t, power=min(2.0, 0.5 + p * 0.7), size=1.1, gain=g - 1, pan=pan, name="guard")
            s.layer(s._name("guard-sleeve"), "cloth", s.when(t) - 0.05, 0.4, g - 11, pan, "sleeves taking it", size=1.2, speed=3, bus="movement")
        elif kind == "clash":
            s.clash(t, power=min(2.0, 0.4 + 0.75 * p), size=0.9 + 0.2 * p, slide=0.2 + 0.1 * (m.get("n", 0) % 3), gain=g, pan=pan, name="clash")
        elif kind == "wall":
            s.slam(t, into=_made(m, "wood"), power=min(2.4, 0.7 + 0.8 * p), size=1.1, through=p >= 2.4, gain=g + 1, pan=pan, name="wall")
        elif kind == "slam":
            s.slam(t, into=floor, power=min(2.4, 0.6 + 0.9 * p), size=1.0 + 0.2 * p, gain=g + min(1.5, p) - 1, pan=pan, name="slam")
        elif kind == "breach":  # a door flies out of its frame
            s.slam(t, into=_made(m, "wood"), power=2.0, size=1.2, through=True, gain=g + 1, pan=pan, name="breach")
            s.boulders(s.when(t) + 0.45, count=5, seconds=0.9, size=0.7, material="wood", gain=g - 7, name="planks") if hasattr(s, "boulders") else None
        elif kind == "step":
            if steps:
                foot += 1
                s.layer(s._name("step"), "step", t, 0.4, g - 9 + 5 * min(1.2, p) - (4 if near(m["t"], 0.09) else 0), pan, "a foot comes down", material=floor, size=0.85 + 0.4 * p + 0.07 * (foot * 3 % 4), speed=min(3.0, 1 + p * 1.6), bus="footsteps")
                tell(kind)
            continue
        elif kind in ("land", "stomp"):
            s.land(t, material=floor, size=0.8 + 0.6 * p, gain=g - 2 + min(p, 2), pan=pan, name="landing")
            if p > 1.2:
                s.layer(s._name("landing-floor"), "strike", t, 0.6, g - 7, pan, "the floor gives", material=floor, size=2.6 * p, hard=0.25, ring=0.5, bus="impacts")
        elif kind == "fall":
            s.bodyfall(t, floor=floor, size=1.0 + 0.1 * p, power=min(2.0, 0.5 + 0.6 * p), gain=g - 1 + min(p, 2), pan=pan, name="bodyfall")
        elif kind == "slide":
            if id(m) not in few:
                continue
            L = max(0.15, m["until"] - m["t"])
            s.layer(s._name("slide"), "scrape", t, L + 0.12, g - 13 + 4 * min(1.6, p), pan, "soles over the floor", material="cloth" if soft or floor in ("wood", "stone", "concrete") else floor, size=1.4, speed=min(5.0, 1.5 + m["speed"] / 9), rough=0.55, fade=(0.02, min(0.2, L * 0.6)), bus="movement")
        elif kind == "scrape":
            L = max(0.1, m["until"] - m["t"])
            if soft:
                s.layer(s._name("scrape-floor"), "scrape", t, L + 0.05, g - 13, pan, "the point drags through the pile", material="cloth", size=0.9, speed=min(5.0, 2 + m["speed"] / 30), rough=0.8, fade=(0.01, min(0.08, L * 0.4)), bus="weapons")
                tell(kind)
                continue
            s.layer(s._name("scrape-steel"), "scrape", t, L + 0.05, g - 8, pan, "the point runs along the wall", material="steel", size=1.1, speed=min(5.5, 2 + m["speed"] / 30), rough=0.6, fade=(0.01, min(0.08, L * 0.4)), bus="weapons")
            s.layer(s._name("scrape-sparks"), "arc", t, L + 0.1, g - 17, pan, "sparks", power=1.0, rate=26, size=0.4, rough=0.7, fade=(0.01, 0.06), bus="weapons")
        elif kind in ("stab", "stuck"):
            made = floor
            s.layer(s._name("stab-in"), "strike", t, 0.7, g - 1, pan, f"the point goes into the {made}", material=made, size=1.8 + p, hard=0.7, ring=0.35, bus="weapons")
            s.layer(s._name("stab-split"), "fracture", t, 0.3, g - 8, pan, "fibres split", material=made if made in ("stone", "ice", "wood", "concrete", "glass", "crystal", "bone", "metal") else "wood", size=1.2, rate=70, rough=0.3, bus="destruction")
            s.layer(s._name("stab-hum"), "blade", s.when(t) + 0.01, 1.1, g - 11, pan, "the shaft shivers", size=2.6, ring=1.2, hard=0.4, bus="weapons")
        elif kind == "clatter":  # a weapon that somebody let go comes down
            s.layer(s._name("clatter-hit"), "strike", t, 0.6, g - 5, pan, "a weapon falls to the floor", material="steel", size=0.7, hard=0.8, ring=0.5, bus="weapons")
            s.layer(s._name("clatter-again"), "strike", s.when(t) + 0.13, 0.5, g - 11, pan, "and once more", material="steel", size=0.6, hard=0.7, ring=0.4, bus="weapons")
        elif kind in ("clinch", "hook", "catch", "throw"):
            s.punch(t, power=0.8, size=1.1, gain=g - 5, pan=pan, name="grab")
            s.layer(s._name("grab-cloth"), "cloth", s.when(t) - 0.08, 0.6, g - 9, pan, "a fist full of coat", size=1.6, speed=3, bus="movement")
            if kind == "throw":
                s.whoosh(s.when(t) + 0.22, size=2.6, speed=1.6, seconds=0.5, edge=0.05, gain=g - 4, pan=pan, name="thrown")
        elif kind == "strain":
            L = max(0.3, m["until"] - m["t"])
            if m.get("with") == "blade":
                s.bind(t + 0.05, L - 0.05, size=1.1, power=min(2.0, p), part=False, gain=g - 3, pan=pan, name="bind")
            s.layer(s._name("strain-cloth"), "cloth", t + 0.05, L, g - 13, pan, "sleeves shaking", size=1.3, speed=1.1, fade=(0.1, 0.15), chain=[{"fx": "tremolo", "rate": 9, "depth": 0.5, "shape": "random"}], bus="movement")
            s.layer(s._name("strain-low"), "rumble", t, L, [[0, g - 24], [L * 0.9, g - 13]], 0, "it tightens", size=3, rough=0.2, rate=6, fade=(0.3, 0.08), bus="impacts")
        elif kind == "unfold":
            s.draw(t, size=1.8, ring=1.0, gain=g - 5, pan=pan, name="unfold")
            s.layer(s._name("unfold-lock"), "strike", s.when(t) + 0.2, 0.3, g - 8, pan, "it locks", material="steel", size=0.6, hard=0.9, ring=0.3, bus="weapons")
        elif kind == "burn":  # something is on fire: a bed that breathes with the movement
            L = m["until"] - m["t"]
            s.layer(s._name("burning"), "fire", t, L, g - 15 + 3 * min(1.6, p), pan, "it burns", size=0.7 + 0.5 * p, crackle=0.55, rough=0.5, fade=(0.06, min(0.12, L * 0.3)), bus="weapons")
        elif kind == "ignite":
            s.ignite(t, size=2.0 + 1.2 * p, gain=g + 1, pan=pan, name="ignite")
        elif kind == "sever":  # nothing for a moment, then the one cut
            s.hush(round(s.when(t) - 0.16, 3), 0.14, -26)
            s.slash(t, size=2.6, into="flesh", hang=0.5, gain=g + 2, pan=pan, name="sever")
            s.layer(s._name("sever-low"), "sub", s.when(t) + 0.1, 0.9, g - 4, 0, "it goes through everything", size=2.6, turn=1.4, bus="impacts")
        elif kind == "ashes":
            s.ignite(t, size=2.4, gain=g - 2, pan=pan, name="ashes")
            s.layer(s._name("ashes-fall"), "fire", s.when(t) + 0.05, 1.6, g - 11, pan, "flakes lift off and go out", size=0.8, crackle=0.9, rough=0.3, fade=(0.05, 1.2), bus="weapons")
        elif kind == "split":  # somebody comes apart: a wet tear and a low weight behind it
            s.slash(t, size=2.4, into="flesh", metal=False, gain=g + 1, pan=pan, name="split")
            s.layer(s._name("split-low"), "sub", s.when(t) + 0.04, 0.6, g - 6, 0, "the weight of it", size=2.2, turn=1.2, bus="impacts")
        elif kind == "wound":  # a cut that opens late
            s.slash(t, size=1.6, into="flesh", metal=False, gain=g, pan=pan, name="wound")
            if m.get("burning"):
                s.ignite(s.when(t) + 0.02, size=2.0, gain=g - 5, pan=pan, name="wound-fire")
        elif kind == "engine":  # a car for as long as it is there: gears, load and revs follow its speed
            L = max(0.4, min(m["until"], s.seconds - t) - m["t"])
            s.drive(t, L, speed=[[a, min(1.0, v)] for a, v in m["revs"] if a <= L], gain=g - 5, pan=pan, name="car")
        elif kind == "skid":
            s.skid(t, max(0.2, m["until"] - m["t"]), size=0.9 + 0.15 * p, gain=g - 5 + 2 * min(1.5, p), pan=pan, name="skid")
        elif kind == "crash":
            s.slam(t, into="metal", power=min(2.4, 0.8 + 0.8 * p), size=1.8, through=True, gain=g + 1, pan=pan, name="crash")
            s.layer(s._name("crash-glass"), "fracture", s.when(t) + 0.01, 0.9, g - 6, pan, "the windows go", material="glass", size=1.2, rate=90, bus="impacts")
            s.layer(s._name("crash-low"), "sub", t, 0.7, g - 5, 0, "the weight of a car", size=2.6, turn=1.2, bus="impacts")
        elif kind == "steam":
            s.breathe(t, seconds=1.2, pace=0.8, gain=g - 4, name="breath")
        elif kind == "charge":
            L = m.get("until", m["t"] + m.get("seconds", 0.6)) - m["t"]
            s.charge(t, t + max(0.3, L), size=2.0 + p, gain=g - 4, name="charge")
        elif kind == "cut":  # a blade through the air, or through what is thin
            s.slash(t, size=1.2 + 0.4 * p, gain=g - 2, pan=pan, name="air-cut")
        elif kind in ("launch", "fly"):
            s.whoosh(s.when(t) + 0.12, size=2.4 + 0.6 * p, speed=2.0, seconds=0.55, edge=0.08, gain=g - 3, pan=pan, name="flight")
        elif kind in ("scar", "pool", "puff", "thread", "rift", "ring", "cloud", "ink"):  # seen, not heard
            continue
        elif kind in ("string", "snap", "fuse"):
            if id(m) not in few:
                continue
            if kind == "string":  # a thread is shot out: thin air, and it sings when it is taut
                L = m["until"] - m["t"]
                s.whoosh(s.when(t) + L * 0.6, size=0.35, speed=min(5.5, 3 + m["speed"] / 250), seconds=max(0.12, min(0.3, L + 0.08)), edge=0.6, gain=g - 9, pan=pan, name="thread-air")
                s.threads(s.when(t) + L, 0.5, count=2, size=1.2, mood=None, how="pluck", gain=g - 8, pan=pan, name="thread-taut")
            elif kind == "snap":
                s.threads(t, 0.5, count=2, size=1.2, mood=None, how="snap", gain=g - 4, pan=pan, name="thread-snap")
            else:
                L = m["until"] - m["t"] + 0.35
                s.layer(s._name("fuse"), "fire", t, L, [[0, g - 14], [L * 0.5, g - 7], [L, g - 24]], pan, "fire runs along it", size=0.8, crackle=0.8, rough=0.8, fade=(0.01, 0.2), bus="weapons")
        elif kind == "blast":
            s.explosion(t, size=2.0 + 1.5 * p, debris=floor, fire=bool(p > 0.8), gain=g - 4 + min(2.5, p), pan=pan, name="blast")
        elif kind == "stroke":
            L = m["until"] - m["t"]
            if m.get("burning"):
                s.layer(s._name("stroke-fire"), "fire", t, L, [[0, g - 14], [min(0.3, L * 0.3), g - 3], [L * 0.6, g - 9], [L, g - 26]], pan, "the sweep stands in the air and burns down", size=2.6, crackle=0.6, rough=0.5, fade=(0.02, 0.3), bus="weapons")
            s.layer(s._name("stroke-hang"), "crescent", t, L, g - 9, pan, "the cut hangs in the air", size=2.2, ring=1.2, turn=-0.6, bus="weapons")
        elif kind == "impact":
            s.layer(s._name("impact-low"), "sub", t, 0.7, g - 5, 0, "everything stands still for a moment", size=2.4, turn=1.2, bus="impacts")
        elif kind == "swing":
            continue
        elif m.get("sound") is False:  # s.mark("crackle", t, sound=False): something to see
            continue
        elif p >= 0.9:  # a moment of somebody's own that has a force: a weight comes down, whatever it is called
            s.impact(t, size=1.6 + 1.4 * p, material=floor, gain=g - 4, pan=pan, name="own-" + "".join(c if c.isalnum() else "-" for c in kind.lower()).strip("-"))
        else:
            s.layer(s._name(f"{kind}-cloth".replace(" ", "-")), "cloth", s.when(t) - 0.05, 0.5, g - 9, pan, kind, size=1.4, speed=3, bus="movement")
        tell(kind)
    return got
