"""What an agent needs who has never seen Flame: which block is which kind of thing, what somebody's words ask for, a first scene that already has all the
parts of a strong move, and a check that says which part is missing. Nothing here judges beauty; it knows what strong effects are made of."""
from __future__ import annotations

import re

from . import elements
from .rng import stream

# How the kit is listed: by what a block is for. Everything in here exists in Scene; what is not named here comes last.
GROUPS = {
    "Made of an element (start here when they name fire, water, blood, lightning, ice, shadow, wind, light, poison, petals)": ["element"],
    "The big thing itself, finished": ["rift", "sun", "black_hole", "domain", "creature", "hydra", "swarm", "roots", "meteor", "tornado", "geyser", "ray", "breath", "aura", "strike", "explosion", "fireball", "great_wave", "crystal", "seal", "nucleus", "whirlpool", "ground_portal", "cleave", "energy_blade"],
    "Simulated and moving pictures (what makes it look expensive)": ["fluid", "film", "fire", "smoke", "ink_cloud", "flipbook", "paint"],
    "Cuts and strokes": ["ink_slash", "slash_storm", "screen_cut", "slash", "arc_cut", "whirl", "feathers", "swing", "fire_arc", "blade_fire", "fire_river", "ablaze"],
    "Threads, ribbons, cloth": ["spider_web", "web", "wrap", "cord", "light_ribbons", "threads", "helix", "bolts", "veil", "scraps"],
    "People and light": ["dissolve", "assemble", "encase", "shatter_body", "drag_under", "act", "perform", "victim", "react", "flinch", "look_of", "portrait", "hand"],
    "The hit": ["ink_frame", "impact_frame", "blast", "flash", "star", "rays", "ring", "hit", "clang", "thud", "dent", "snap", "shatter", "shatter_seal"],
    "The ground": ["crater_pit", "chasm", "crater", "debris_storm", "debris", "upheaval", "veins", "scar", "pool", "lake", "crystals", "frost", "ripple", "heave", "splash", "dust", "puff", "ruin", "scuff", "grind"],
    "The air and what is left": ["embers", "motes", "mist", "pull", "beam", "glow", "light", "sparks", "floaters", "shed"],
    "Time and the camera": ["mark", "shot", "cut", "last_look", "end_film", "shake", "punch", "dim", "grey", "freeze", "hitstop", "time_stop"],
    "Building parts of your own": ["add", "asset", "sculpt", "point", "move", "thing", "prop", "sheet", "world", "save"],
}

# Words people use, and the block that already is that thing. (pattern, block, what to say about it)
THINGS = [
    (r"dragons?|serpents?|leviathan", "creature", "s.creature: a sculpted beast that flies a path; or s.swarm(..., [(0, 'burst'), (0.8, 'dragon')]) for one of light"),
    (r"hydra|headed|heads", "hydra", "s.hydra(heads=...)"),
    (r"rift|portal|tear|tears|dimension|gate|crack(?:s)? in the sky|eye", "rift", "s.rift(inside='eye' | 'nebula' | 'void' | 'fire'): the sky tears open"),
    (r"suns?|solar|supernova|star ?ball|spirit ?bomb|giant fireball", "sun", "s.sun: a boiling sun that grows with every blow and can be cut in two"),
    (r"black hole|singularity|gravity", "black_hole", "s.black_hole"),
    (r"domain|realm", "domain", "s.domain for the sky and floor, s.rift in it"),
    (r"meteors?|comets?|asteroids?", "meteor", "s.meteor"),
    (r"tornado|cyclone|twister|hurricane", "tornado", "s.tornado"),
    (r"explosions?|explode|explodes|boom|nuke|bomb|blast", "explosion", "s.explosion, or element.hit / element.finish"),
    (r"beams?|lasers?|ray|cannon|kame\w*", "ray", "s.ray, a hard beam; s.breath when it should billow"),
    (r"breath|breathes|breathing fire|flamethrower", "breath", "s.breath(a, b)"),
    (r"swords?|katanas?|blades?|slash\w*|cuts?|slic\w*|scythe|samurai|ninja", "cuts", "element.cut two or three times, faster each time; s.slash_storm; s.screen_cut for the last one"),
    (r"auras?|power ?ups?|charg\w*|transform\w*|awaken\w*|super", "charge", "element.charge(who='caster')"),
    (r"teleport\w*|vanish\w*|disappear\w*|ghost|soul|spirit|dissolv\w*|dies|death", "dissolve", "s.dissolve and s.assemble"),
    (r"roots?|trees?|vines?|tentacles?|plants?|nature|wood", "roots", "s.roots(reach=who)"),
    (r"webs?|threads?|strings?|spiders?|chains?|ropes?", "web", "s.spider_web behind them, s.cord from her hands to them, s.wrap round them and crush; s.web(lines) for threads of your own"),
    (r"crystals?|gems?|diamonds?", "crystals", "s.crystals and s.crystal"),
    (r"magic circles?|seals?|runes?|spells?|summon\w*|rituals?|wizards?|mages?", "seal", "s.seal, upright or on the floor"),
    (r"wings?|angels?|phoenix|birds?|swarms?|particles?|galax\w*|stars?", "swarm", "s.swarm(..., [(0,'burst'), (0.8,'wings')]): thousands of flecks that become things"),
    (r"earthquakes?|crater|ground|smash\w*|slams?|stomps?|punch\w*|fists?", "slam", "element.finish on the ground: crater, stone, ring"),
    (r"time ?stops?|frozen time|slow ?mo\w*", "time_stop", "s.time_stop"),
]
FIGHT = r"\b(?:fights?|fighting|vs\.?|versus|duel\w*|battle\w*|brawl|clash\w*|against)\b"
STAGE = {"fire": "dusk-arena", "water": "moonlit-sea", "blood": "night-arena", "lightning": "night-arena", "ice": "night-arena", "shadow": "blood-moon", "wind": "dusk-arena", "light": "dusk-arena", "poison": "night-arena", "blossom": "dusk-arena"}


WHO = {"fire": ("swordsman", "demon"), "water": ("monk", "demon"), "blood": ("weaver", "swordsman"), "lightning": ("mage", "demon"), "ice": ("mage", "swordsman"), "shadow": ("demon", "king"), "wind": ("monk", "swordsman"), "light": ("king", "demon"),
       "poison": ("mage", "swordsman"), "blossom": ("weaver", "demon")}  # who casts it, and at whom


# Series people name when they mean a way of drawing. What to take from each is the craft, in general words; its people, names, marks and moves stay with their owners.
STYLES = [
    (r"demon ?slayer|kimetsu\w*", "inked sword cuts made of one element that streams like a coloured woodblock print; the element is far bigger than the person; stillness, one breath, then a run of cuts that join into one river; flat bright tones with dark outlines"),
    (r"jujutsu ?kaisen|jjk", "heavy bodies, black and one burning colour, drawn impact frames, a world of its own that closes over the fight (s.domain, s.rift, element shadow)"),
    (r"dragon ?ball\w*|dbz", "a long charge that shakes the ground, a hard beam that meets another, craters, speed so high that only the hits are seen (element.charge, s.ray, s.crater_pit)"),
    (r"naruto|boruto", "hand poses, a ball or a storm of energy in one palm, smoke, a run-up along the ground (s.nucleus, element.throw)"),
    (r"one ?piece", "a huge wind-up, a fist far too big, white shock rings, sky and sea that split (s.feathers, s.ring, s.cleave)"),
    (r"bleach", "one black and coloured crescent as wide as the street, silence before it, the picture turned to ink (element shadow, s.screen_cut, s.ink_frame)"),
    (r"solo ?leveling", "violet black flames on the floor, shapes rising out of it, glowing eyes, afterimages (element shadow, s.assemble, s.roots)"),
    (r"chainsaw ?man|attack ?on ?titan|aot|my ?hero\w*|mha|one ?punch ?man|opm|anime", "few drawings for the blows and many for the camera, held poses on contact, drawn impact frames, speed lines, hard colours"),
]


def style(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Takes the names of series out of a sentence, so that "demon slayer" is not heard as a demon: (the rest, [(name, what makes that look)])."""
    found, low = [], text.lower()
    for pat, how in STYLES:
        if m := re.search(rf"\b(?:{pat})\b", low):
            found.append((m.group(0), how))
            low = low.replace(m.group(0), " " * len(m.group(0)))
    return low, found[:1] if found and found[0][0] == "anime" else [q for q in found if q[0] != "anime"]


def heard(text: str) -> dict:
    """What somebody's sentence asks for."""
    low, looks = style(text)
    text = low
    things, seen = [], set()
    for pat, key, how in THINGS:
        if (m := re.search(rf"\b(?:{pat})\b", low)) and key not in seen:
            seen.add(key)
            things.append({"word": m.group(0), "block": key, "how": how})
    return {"elements": [{"name": n, "word": w} for n, w in elements.heard(text)], "things": things, "styles": looks, "fight": bool(re.search(FIGHT, low))}


def pick(text: str) -> str:
    """The element of a move whose words name none: another one for other words, always the same for the same."""
    return ("lightning", "shadow", "fire", "blood", "light")[int(stream(7, "pick", text.strip().lower()).integers(0, 5))]


def starter(id: str, title: str, ask: str) -> str:
    """A first scene out of somebody's words: all five beats, their element, the things they named, a camera. It is meant to be changed, but it is not a toy."""
    q = heard(ask)
    names = [e["name"] for e in q["elements"]] or [pick(ask)]
    e1, blocks = names[0], {t["block"] for t in q["things"]}
    pal = elements.ELEMENTS[e1]["palette"]
    pal = f'"{pal}"' if isinstance(pal, str) else repr(tuple(pal))
    L = [f'"""{title}. Run `flame make {id}`, then `flame look {id}` and `flame watch {id}`."""', "from flame.kit import Scene", "",
         f's = Scene("{id}", "{title}", 8.5, palette={pal}, world="{STAGE[e1]}", caster=(-7, 0, -4),', f"          prompt={ask!r})", "",
         "# 1. The beats. A move is a small story: gather, grow, a quiet breath, the hit, what it leaves. Move these and everything moves along.",
         'gather, grow, quiet, hit = s.mark("gather", 0.25), s.mark("grow", 1.5), s.mark("quiet", 3.35), s.mark("hit", 3.7)',
         "X, Y, Z = C = (6, 7, -30)   # where it lands", f'power = s.element("{e1}")   # knows how to cut, hit, charge, throw, trail and finish in its own moving art']
    if len(names) > 1:
        L.append(f'other = s.element("{names[1]}")')
    who, foe = WHO.get(e1, ("swordsman", "demon"))
    L += ["", "# 2. People act. The caster winds up and follows through; the target floats, struggles and is thrown.",
          f's.look_of(outfit="{who}", accent=power.pal.main)   # or "swordsman", "weaver", "mage", "king", "monk", "demon", or your own `wears`',
          's.act([(0, "ready"), (gather, "gather", "back-out"), (grow, "both-up", "ease-in-out"), (quiet, "wind-up", "ease-in-out"), (hit, "slash", "expo-out"), (hit + 1.4, "brace", "ease-in-out")])',
          f's.victim("target", (X, 3, Z), pose="struggle", outfit="{foe}")', "", "# 3. Gather and grow: something new joins every half second, each thing bigger and faster than the last.", "power.charge(gather, quiet - gather, \"caster\")"]
    if "rift" in blocks:
        L.append('s.rift(gather + 0.3, 7.6 - gather, (4, 34, -80), 95, angle=100, inside="eye")')
    if "black_hole" in blocks:
        L.append("s.black_hole(grow, hit, (X, 16, Z - 14), 12)")
    if "sun" in blocks:
        L.append('s.sun(grow, hit - grow + 1.6, (X, 13, Z - 9), [(0, 3, "back-out"), (0.5, 12), (1.1, 20, "back-out"), (hit - grow, 27)], split=hit, angle=70)')
    if "seal" in blocks:
        L.append("s.seal(gather + 0.2, quiet - gather, (X, 0.1, Z), 34)")
    if "web" in blocks:
        L += ['s.cord(gather + 0.7, hit - gather - 0.7, s.hand("left"), "target", 0.9, power.pal, pluck=[grow, quiet])   # it comes out of the hand and takes them',
              's.spider_web(grow, hit - grow + 0.4, (X, 6, Z - 2), 32, palette=power.pal, cut=hit, pluck=[grow + 0.8, quiet])', 's.wrap("target", grow + 0.5, hit - grow - 0.45, power.pal, crush=quiet + 0.1)']
    if "roots" in blocks:
        L.append('s.roots(grow, 6.6, (X, 0, Z), 11, 13, reach=(X, 5, Z))')
    if "hydra" in blocks:
        L.append('s.hydra("beast", grow, 8.4 - grow, (X, 0, Z - 30), heads=3, height=52)')
    elif "creature" in blocks:
        L += ["# It comes out of the dark behind, circles over them, dives into the target exactly on the hit and rises again. `travel` = studs along the path.",
              "way = [(-90, -20, -120), (-60, 22, -100), (-18, 40, -78), (26, 38, -66), (44, 24, -48), (30, 12, -34), (X, 6, Z), (-24, 16, -40), (-52, 40, -66), (-30, 58, -92), (30, 60, -110), (90, 70, -130)]",
              's.creature("beast", 8.4 - gather, way, [[0, 30], [grow - gather, 118, "ease-out"], [quiet - gather, 172, "ease-in-out"], [hit - gather + 0.04, 236, "expo-in"], [5.2, 330, "ease-out"], [8.4 - gather, 372]],',
              f'           jaw=[[0, 8], [quiet - gather - 0.2, 14], [hit - gather - 0.08, 62, "back-out"], [hit - gather + 0.5, 12]], at=gather, scale=1.35, length=104, colors={pal})']
    elif "swarm" in blocks:
        L.append('s.swarm(grow, quiet - grow + 0.4, (X, 11, Z), [(0, "galaxy"), (0.7, "wings"), (quiet - grow + 0.1, "burst")], 1600)')
    if "meteor" in blocks:
        L.append("s.meteor(hit, (X, 0, Z), seconds=1.6)")
    if "tornado" in blocks:
        L.append("s.tornado(grow, 6.4, (X, 0, Z - 10), 60, 18)")
    if blocks & {"ray", "breath"}:
        L.append("power.throw(quiet - 0.55, (-5, 5, -6), C, 7, 0.9)")
    else:
        L += ["for i, (t, angle) in enumerate(((grow + 0.3, -30), (grow + 0.85, 150), (grow + 1.2, 20), (grow + 1.42, 200))):   # cuts, each sooner after the last",
              f"    {'(other if i % 2 else power)' if len(names) > 1 else 'power'}.cut(t, (X - 1 + i, 6 + i % 2, Z), 17 + 3 * i, angle, flip=i % 2 == 1)", "    s.shake(t, 0.3 + 0.1 * i, 0.25)"]
    if "crystals" in blocks:
        L.append("s.crystals(grow + 0.4, (X, 0, Z), 34, 20, 5.0)")
    L += ["", "# 4. One quiet breath: dark, almost still, everything pulled into one point. Then everything at once.", "s.dim(quiet, hit - quiet, 0.75, 0.10, 0.02)", "s.star(quiet + 0.08, C, 14, hit - quiet - 0.08)", "s.pull(quiet, hit - quiet, C, 30, 160)"]
    if "cuts" in blocks:
        L.append("s.screen_cut(hit - 0.10, C, 0.35, 80, behind=6)")
    L += ["power.finish(hit, C, 38)   # drawn impact frame, crossed cuts, burst, crater, ring, and what goes on burning"]
    if "dissolve" in blocks:
        L.append('s.dissolve(hit + 0.9, "target", 2.4)   # they come apart into light')
    else:
        L.append('s.move("target", hit + 0.12, [(0, (0, 0, 0)), (0.10, (0.6, 1.5, -3), "expo-out"), (0.9, (9, 13, -46), "ease-out"), (1.7, (15, -2, -78), "ease-in")], turn=[(0, (0, 0, 0)), (1.7, (-420, 60, 200), "ease-out")])   # the blow throws them out of the picture')
    L += ["", "# 5. The camera is part of the move: low, close, turning, one hard cut at the hit, then a last look at what is left.",
          "s.shot(0, (-14, 2.6, 7), (-4, 5, -8), 50, 4)", 's.shot(grow, (-7, 2.4, 9), (-1, 7, -16), 58, -3, "ease-in-out")', 's.shot(quiet, (-1.5, 2.6, 7), (-1, 7, -26), 50, 4, "ease-in-out")',
          "s.cut(hit + 0.02, (-1, 2.4, 9), (0, 10, -30), 66, -5)", 's.shot(hit + 0.9, (-2, 3.6, 11), (0, 9, -30), 60, 0, "ease-out")',
          *(['s.shot(hit + 2.6, (2, 6, 5), (0, 6, -28), 52, 2, "ease-in-out")', 's.shot(8.5, (-0.5, 1.8, 4.5), (-4, 8, -28), 46, -2, "ease-in-out")', "s.end_film(8.1)   # stop while it is still beautiful"]
            if blocks & {"rift", "hydra", "creature", "tornado", "swarm", "dissolve"} else ["s.last_look(hit + 1.6, C, 38)   # from above, down into the wound it left, with the caster small at its edge"]), "s.save()", ""]
    return "\n".join(L)


# --- the check ---------------------------------------------------------------------------------------------------------------
def check(data: dict, moving: set[str], markers: dict) -> list[dict]:
    """What strong effects have and whether this one has it: [{what, has, try}]. `moving` = the assets that are flipbooks. It counts parts; it cannot see."""
    L, T = [l for l in data["layers"] if l["kind"] not in ("camera", "path", "pose", "sound")], data["durationSeconds"]
    begin = lambda l: markers.get(l.get("startMarker"), 0.0) + l.get("offsetSeconds", 0.0)
    until = lambda l: begin(l) + (l.get("durationSeconds") or max(l.get("lifetimeSeconds", [0.5]) if isinstance(l.get("lifetimeSeconds"), list) else [0.5]))
    hit = next((t for w in ("hit", "impact", "slam", "strike", "boom", "blast") for m, t in sorted(markers.items(), key=lambda q: q[1]) if w in m), None)
    if hit is None:  # the moment most things begin at
        starts = sorted(begin(l) for l in L)
        hit = max(starts, key=lambda t: sum(1 for q in starts if t <= q < t + 0.25), default=T / 2)
    alive = {"river", "strand", "swarm", "surface", "spine", "liquid", "ribbon"}
    lives = [l for l in L if l["kind"] in alive or l.get("asset") in moving or l.get("skin") in moving or l.get("scroll")]
    flat = [l for l in L if l["kind"] == "shape" and not l.get("asset") and not l.get("skin") and l.get("shape", "Block") in ("Block", "Cylinder", "Wedge")]
    burst = [l for l in L if hit - 0.05 <= begin(l) < hit + 0.45]
    before = [l for l in L if hit - 0.32 <= begin(l) < hit - 0.02]
    after = [l for l in L if until(l) > hit + 1.2 and l["kind"] not in ("post",)]
    cams = [l for l in data["layers"] if l["kind"] == "camera"]
    turns = sum(len(l.get("position", [])) if isinstance(l.get("position"), list) else 1 for l in cams)
    lights, kinds = [l for l in L if l["kind"] == "light"], {l["kind"] for l in burst}
    dim = any(l["kind"] == "post" and hit - 0.8 <= begin(l) <= hit for l in L)
    row = lambda what, has, fix: {"what": what, "has": bool(has), "try": fix}
    return [
        row(f"surfaces that move: simulated fluids, flipbooks, streams, swarms ({len(lives)} of {len(L)} layers)", len(lives) >= max(4, 0.12 * len(L)), 'power = s.element("fire"), then power.cut / charge / hit; s.fluid with s.film; s.swarm; s.web; s.light_ribbons'),
        row("no bare blocks standing in for light, blood or threads" + (f" ({len(flat)} found)" if flat else ""), len(flat) <= 1, "s.cord and s.web for threads, power.trail for streams, s.breath and s.ray for beams"),
        row("something gathers before the hit", hit > 0.9 and any(begin(l) < hit - 0.8 for l in L), "power.charge(at, seconds, who), s.pull, s.light_ribbons, s.seal, s.whirlpool"),
        row("a quiet, dark breath right before the hit", dim and len(before) <= max(6, len(burst)), "s.dim(hit - 0.35, 0.35), one s.star, nothing else starting"),
        row(f"many different things in the first half second of the hit ({len(burst)} layers of {len(kinds)} kinds)", len(burst) >= 12 and len(kinds) >= 5, "power.finish(hit, where), or s.ink_frame, s.explosion, s.feathers, s.ring, s.rays, s.debris together"),
        row("a drawn or inverted impact frame", any(l["id"].startswith(("ink-frame", "invert", "impact")) or l.get("invert") for l in L) or any(l["kind"] == "post" and l.get("flash") for l in burst), "s.ink_frame(hit, where), once or twice in the whole film"),
        row(f"light that falls on the ground and the people ({len(lights)} lights)", len(lights) >= max(2, T / 2.5), "s.light(at, seconds, where, power, reach) with every big thing"),
        row("the ground is hurt", any(re.match(r"crater|slab|crust|chasm|scar|veins|spike|crack|debris|dent|pit|splash|frost", l["id"]) or l["kind"] in ("debris", "fracture") for l in L if begin(l) >= hit - 0.1), "s.crater_pit, s.debris, s.veins, s.scar"),
        row(f"something goes on after it ({max(0.0, max((until(l) for l in after), default=hit) - hit):.1f} s)", len(after) >= 4 and T - hit >= 1.4, "leave 1.5 to 3 s: s.embers, s.mist, s.scar, a second smaller burst, s.last_look(hit + 1.5, where)"),
        row(f"a camera that directs ({turns} places in {T:g} s)", turns >= max(3, T / 2.2), "s.shot every 0.6 to 1.5 s, and s.cut one frame after the hit to a lower, wider place"),
        row("the picture shakes when it lands", any("shake" in l["id"] or l.get("shake") for l in data["layers"]), "s.shake(hit, 1.5, 0.7), s.punch(hit)"),
    ]


__all__ = ["GROUPS", "THINGS", "heard", "starter", "check", "pick"]
