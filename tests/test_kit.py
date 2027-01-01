"""The authoring kit: every block works with its simplest call, explains itself, and the guide shows calls that are real."""
import json
import re

import numpy as np
import pytest
from conftest import ROOT

from flame import assets, kit, paint
from flame.core import FlameError
from flame.real import GUNS, MADE
from flame.project import Project, layer_span, validate
from flame.sculpt import Model

AT = (0, 0, -16)
UP = (0, 8, -16)
SWEEP = [(0.8 + 0.05 * i, (i * 0.8 - 2, 0, -12)) for i in range(6)]  # a road over the floor
ARC = [(0.8 + 0.04 * i, (i - 3, 3, -10), (i * 1.6 - 5, 4 + i * 0.4, -12)) for i in range(7)]  # what a blade passes: inner and outer end
# The simplest useful call of every block. A block that is missing here fails the test below, so none stays untried.
CALLS = {
    "place": lambda s: s.place("caster", 1),
    "world": lambda s: s.world("night-arena", fog={"near": 40}), "mark": lambda s: s.mark("extra", 1), "time": lambda s: s.time("hit+0.1"), "point": lambda s: s.point("spot", UP), "hand": lambda s: s.hand("left"),
    "add": lambda s: s.add("light", 0, 1, UP, "raw", brightness=2, range=20, color="#FFFFFF"), "asset": lambda s: s.add("card", 0, 1, UP, "own", asset=s.asset("radial-glow"), size=4),
    "paint": lambda s: s.add("card", 0, 1, UP, "own", asset=s.paint("torn-ring", 256), size=4), "flipbook": lambda s: s.add("card", 0, 1, UP, "moving", asset=s.flipbook("fire-puff", 512, 4, 1.0), size=4),
    "blood": lambda s: s.blood(0.4, [{"t": [0], "p": [(0, 3, 0)], "n": [(0, 1, 0)], "half": (0.4, 0.4), "way": (1, 0, 0)}]),
    "lake": lambda s: s.lake(0.5, 1.5, AT), "last_look": lambda s: s.last_look(1.4, AT), "end_film": lambda s: s.end_film(2.0), "start_film": lambda s: s.start_film(0.3), "change": lambda s: [s.light(0, 1, UP), s.change("light", brightness=2)],
    "shot": lambda s: s.shot(1.0, (0, 5, 12), (0, 4, -10), 60, 3), "cut": lambda s: s.cut(1.5, (4, 5, 12), (0, 4, -10)), "shake": lambda s: s.shake(1, 1.0), "focus": lambda s: s.focus(0.5, (0, 4, -10)), "handheld": lambda s: s.handheld(0.3), "punch": lambda s: s.punch(1), "flash": lambda s: s.flash(1), "impact_frame": lambda s: s.impact_frame(1), "dim": lambda s: s.dim(0.5, 0.4),
    "act": lambda s: s.act([(0, "ready"), (1, "slam", "expo-out")]), "look_of": lambda s: s.look_of(torso="#101010", glow=1), "victim": lambda s: s.victim("someone", UP), "move": lambda s: s.move(s.victim("thrown", UP), 1, [(0, (0, 0, 0)), (0.5, (6, 4, 0), "expo-out")]),
    "prop": lambda s: s.prop(at=(0, 1, -20), scale=2),
    "light": lambda s: s.light(0, 1, UP), "glow": lambda s: s.glow(0, 1, UP), "star": lambda s: s.star(0, UP), "sparks": lambda s: s.sparks(1, UP), "motes": lambda s: s.motes(0, 1, UP), "pull": lambda s: s.pull(0, 1, UP), "beam": lambda s: s.beam(0, 1, AT), "embers": lambda s: s.embers(1, 1, AT), "scar": lambda s: s.scar(1, 1, AT),
    "rays": lambda s: s.rays(1, UP), "mist": lambda s: s.mist(0, 2, UP), "pool": lambda s: s.pool(0, 2, AT), "veins": lambda s: s.veins(1, 1, AT), "ring": lambda s: s.ring(1, AT), "debris": lambda s: s.debris(1, AT), "debris_storm": lambda s: s.debris_storm(1, AT), "upheaval": lambda s: s.upheaval(1, AT), "crater_pit": lambda s: s.crater_pit(1, AT, 20),
    "dust": lambda s: s.dust(1, AT), "crater": lambda s: s.crater(1, AT), "ripple": lambda s: s.ripple(1, AT), "heave": lambda s: (s.world("moonlit-sea"), s.heave(0.5, AT)), "splash": lambda s: s.splash(1, AT), "shed": None, "water_body": None, "water_drop": lambda s: s.water_drop(1, AT), "creature": None, "along": None,
    "energy_blade": lambda s: s.energy_blade(0, 2), "arc_cut": lambda s: s.arc_cut(1, (-8, 6, -16), (8, 9, -16)), "slash": lambda s: s.slash(1, UP), "cleave": lambda s: s.cleave(UP, 8, cut=0.4, open=0.9, shatter=1.6), "bolts": lambda s: s.bolts(0, 1, UP), "whirl": lambda s: s.whirl(0, 1.5, UP), "feathers": lambda s: s.feathers(1, UP), "floaters": lambda s: s.floaters(0, 1, AT),
    "seal": lambda s: s.seal(0, 1.5, UP, 14, upright=True), "shatter_seal": lambda s: s.shatter_seal(1, UP), "helix": lambda s: s.helix(0, 1.5, AT), "sword": lambda s: s.sword(0, 2, "fire"), "thing": lambda s: s.thing("blade", s.asset("winged-sword"), 0, 2, UP), "crystal": lambda s: s.crystal(0, 2, AT), "crystals": lambda s: s.crystals(1, AT), "nucleus": lambda s: s.nucleus(0, 1, UP),
    "sheet": None, "veil": lambda s: s.veil(0, 2, [(0, s.sheet(UP, 10, 6)), (1.5, s.sheet(UP, 14, 8, billow=3), "ease-in-out")]), "scraps": lambda s: s.scraps(1, UP), "threads": lambda s: s.threads(0, 1, [((0, 5, 0), UP)]), "fireball": lambda s: s.fireball(1, UP), "blast": lambda s: s.blast(1, AT), "black_hole": lambda s: s.black_hole(0, 1.8, UP), "domain": lambda s: s.domain(0, 2),
    "ray": lambda s: s.ray(1, 0.8, (0, 4, -2), (0, 4, -40), charge=0.6), "aura": lambda s: s.aura(0.5, 1.5), "strike": lambda s: s.strike(1, AT), "frost": lambda s: s.frost(1, 1.5, AT), "encase": lambda s: s.encase(s.victim("cold", UP), 0.8, 1.6), "chasm": lambda s: s.chasm(1, (0, -6), (3, -40), 8, line="#FFC860"), "meteor": lambda s: s.meteor(1.2, AT), "tornado": lambda s: s.tornado(0, 2, AT), "geyser": lambda s: s.geyser(0.4, AT), "spot": lambda s: s.star(1, s.spot(UP, 1)),
    "shatter": lambda s: s.shatter(1, s.asset("seal-relief"), UP, turn=(90, 0, 0), since=0.2),
    "last_face": lambda s: s.last_face(1.5, AT),
    "beaten_shot": lambda s: (s.victim("struck", (AT[0], 0.7, AT[2]), pose="sprawled"), s.beaten_shot(1, "struck")),
    "sky": lambda s: s.sky("#C0203A", moon=(0.2, 0.4, -1)), "style": lambda s: (s.style("voxel"), s.debris(0.5, AT)),
    "hit_shot": lambda s: (s.victim("struck", AT, outfit="demon"), s.hit_shot(1, "struck")),
    "grey": lambda s: s.grey(0.5, 1), "hitstop": lambda s: (s.debris(1, AT), s.hitstop(1)), "freeze": lambda s: (s.debris(0.5, AT), s.freeze(1, 0.6)), "time_stop": lambda s: (s.debris(0.5, AT), s.time_stop(1, 0.8)),
    "hit": lambda s: s.hit(1, UP, (0, 0, -1), 1.4), "clang": lambda s: s.clang(1, UP, floor=0), "thud": lambda s: s.thud(1, AT), "scuff": lambda s: s.scuff(0.8, SWEEP), "grind": lambda s: s.grind(0.8, SWEEP), "puff": lambda s: s.puff(1, AT),
    "swing": lambda s: s.swing(0.8, ARC), "ablaze": lambda s: s.ablaze(0.8, ARC), "crackle": lambda s: s.crackle(0.8, ARC), "fire_arc": lambda s: s.fire_arc(0.8, ARC), "fuse": lambda s: s.fuse(1, AT, UP), "snap": lambda s: s.snap(1, UP), "dent": lambda s: s.dent(1, UP, (0, 0, 1)),
    "react": lambda s: s.react(s.victim("prey", UP), [(0.5, "brace"), (1, "struggle", "expo-out")]), "flinch": lambda s: s.flinch(s.victim("prey", UP), 1),
    "film_night": lambda s: s.film_night(),
    "hydra": None, "perform": None, "roar": None, "sculpt": None, "data": None, "save": None,
}
BLOCKS = [n for n, f in vars(kit.Scene).items() if not n.startswith("_") and n != "palette" and callable(getattr(f, "__func__", f)) and not isinstance(f, property)]


def thief(s):
    s.victim("thief", (-6, 3, -4), pose="ready", floats=0, outfit="street")
    return s.treasure("egg", AT)


STORY = {  # blocks of dragon.py, heist.py, theirs.py, blocks.py, reveal.py, disasters.py, turned.py
    "dragon": lambda s: s.dragon("dragon", (0, 0, -30)).wake(0.4), "treasure": lambda s: s.treasure("chest", AT), "steals": lambda s: s.steals("thief", thief(s), 1.0), "carries": lambda s: s.carries("thief", thief(s), 0.5, (4, 0, -2)),
    "caught": lambda s: s.caught("thief", thief(s), 0.4, (0, 20, -30)), "flees": lambda s: (thief(s), s.flees("thief", 0.4, (8, 0, 9))), "burnt": lambda s: (thief(s), s.burnt("thief", 0.4, 2.0)), "their_map": lambda s: s.their_map(),
    "cubes": lambda s: s.cubes(1, AT, over=0.3), "hoop": lambda s: s.hoop(1, AT, 20),
    "rattles": lambda s: s.rattles(s.treasure("egg", AT), [0.3, 0.7]), "hatches": lambda s: s.hatches(s.treasure("egg", AT), 1.0, 0.3), "shell_cap": lambda s: s.shell_cap(s.dragon("pet", AT, baby=True, at=0.8), s.treasure("egg", AT), 0.8, 1.6),
    "opens": lambda s: s.opens(s.treasure("chest", AT), 1.0), "rises": lambda s: s.rises(s.treasure("crown", AT), 0.5), "pillar": lambda s: s.pillar(1, 1, AT), "halo": lambda s: s.halo(0.5, 1.5, UP), "confetti": lambda s: s.confetti(0.5, UP),
    "looks_up": lambda s: s.looks_up(s.crowd(AT), 0.4), "runs": lambda s: s.runs(s.crowd(AT), 0.2, AT, 12, 1.0), "scattered": lambda s: s.scattered(s.crowd(AT), 0.4, (0, 0, -30)), "sucked_in": lambda s: s.sucked_in(s.crowd(AT), 0.3, (0, 30, -20), 1.2),
    "gets_up": lambda s: (s.scattered(s.crowd(AT, 1), 0.1, (0, 0, -20), 8, 3), s.gets_up("fan", 1.5)),
    "climbs_out": lambda s: s.climbs_out(s.victim("boss", (0, 21, -50), scale=7, floats=0, outfit="king"), 0.1, 1.5), "pounds": lambda s: s.pounds(s.victim("boss", (0, 21, -50), scale=7, floats=0, outfit="king"), 1.2),
    "letters": lambda s: s.letters(0.3, 1.8, UP, "Rank 5!"), "crowd": lambda s: s.crowd(AT), "leans_in": lambda s: s.leans_in(s.crowd(AT), 0.5), "gasp": lambda s: s.gasp(s.crowd(AT), 1), "cheers": lambda s: s.cheers(s.crowd(AT), 0.8, 1.4),
    "small": lambda s: s.thing("one", s.small("bricks")[0], 0.5, 1, UP), "small_look": lambda s: s.add("debris", 0.5, None, UP, "own", asset=s.small("coins")[0], count=4, sizeRange=[1, 2], speed=[4, 9], lifetimeSeconds=[1, 1.2], **s.small_look("coins")),
    "turns_into": lambda s: s.turns_into(s.victim("them", UP), "coins", 0.4), "bursts": lambda s: s.bursts(s.victim("them", UP), 1.0, "gems"), "throws": lambda s: s.throws("coins", 1, AT, 100), "fountain": lambda s: s.fountain("coins", 1, AT),
    "rains": lambda s: s.rains("coins", 0.4, 0.8, AT), "heap": lambda s: s.heap("coins", 1, AT), "gathers": lambda s: s.gathers("coins", 0.6, 1.4, AT, (0, 18, -20)), "giant": lambda s: s.giant("coins", 0.6, AT, 1.5), "drawn_in": lambda s: s.drawn_in(s.victim("prey", UP), 0.4, (0, 20, -40), 1.4),
}


REAL = {  # blocks of real.py, model.py, wrecks.py, standins.py: the realistic side
    "fire_sheet": lambda s: s.add("card", 0, 1, UP, "own", asset=s.fire_sheet("fireball"), size=4), "street": lambda s: s.street("dusk"), "vault": lambda s: s.vault(hole=(11, 11)),
    "gunfire": lambda s: s.gunfire(0.3, s.stand_in_gun("rifle"), "rifle", shots=3, target=AT, made="metal"), "bullet_hit": lambda s: [s.bullet_hit(0.1 * i, AT, made=m) for i, m in enumerate(MADE)],
    "burning": lambda s: s.burning(0.2, 1.8, AT, 4), "real_explosion": lambda s: [s.real_explosion(0.2 + 0.6 * i, AT, 12, k) for i, k in enumerate(("fuel", "tnt", "grenade"))],
    "shooter": lambda s: s.shooter(s.stand_in_gun("pistol"), "pistol"), "wreck": lambda s: s.wreck(0.5, s.stand_in_car()["binding"]), "car_explodes": lambda s: s.car_explodes(0.5, s.stand_in_car(where=AT), fuse=0.3), "rocked": lambda s: s.rocked(s.stand_in_car(where=AT)["binding"], 0.5, (0, 0, -40)), "gone": lambda s: s.gone(0.5, s.stand_in_dynamite(AT)[0]),
    "face": lambda s: s.star(0.2, s.face(s.stand_in_vault_door(AT), out=0.5)), "lit_charge": lambda s: s.lit_charge(0.2, 1, s.stand_in_dynamite(AT)[1]), "door_blown": lambda s: s.door_blown(0.5, s.stand_in_vault_door(AT)),
    "rocket": lambda s: s.rocket(0.2, (-6, 5, 0), AT, 12, speed=200), "grenade": lambda s: [s.grenade(0.1, (-6, 5, 0), AT, k, fuse=0.9) for k in ("frag", "molotov", "smoke", "flash")],
    "cut_open": lambda s: s.cut_open(0.1, 0.9, (0, 5, -20), size=4, way="laser", beam=(4, 5, -8)), "beam_line": lambda s: s.beam_line(0.2, 1.0, (-4, 4, -20), (4, 4, -20)), "window_breaks": lambda s: s.window_breaks(0.5, (0, 5, -20)),
    "car_crash": lambda s: s.car_crash(0.5, s.stand_in_car(where=AT), fire=True), "stand_in_station": lambda s: s.stand_in_station(AT), "station_explodes": lambda s: s.station_explodes(0.1, s.stand_in_station(AT), every=0.4), "fire_run": lambda s: s.fire_run(0.2, [(-8, 0, -20), (0, 0, -24), (8, 0, -20)], 0.8), "fire_jet": lambda s: s.fire_jet(0.2, 1.6, AT, 14),
    "hydrant": lambda s: s.hydrant(0.2, 1.8, AT), "rotor_wash": lambda s: s.rotor_wash(0.2, 1.8, AT), "nitro": lambda s: s.nitro(0.2, 1.5, s.stand_in_car(where=AT)), "backfire": lambda s: s.backfire(0.2, s.stand_in_car(where=AT)), "police_lights": lambda s: s.police_lights(0, 2.3, s.stand_in_car(where=AT)),
    "helicopter": None, "rotor": lambda s: s.rotor(AT, 12), "scrape": lambda s: s.scrape(0.2, 1.5, AT), "hot_sparks": lambda s: s.hot_sparks(0.5, AT), "money": lambda s: s.money(0.2, AT, 20),
    "surface": None, "model": None, "town": None, "car": None, "gun": None, "stand_in_gun": lambda s: [s.stand_in_gun(k, name=k) for k in GUNS], "stand_in_vault_door": lambda s: s.stand_in_vault_door(AT), "stand_in_dynamite": lambda s: s.stand_in_dynamite(AT),
}


def scene(root):
    s = kit.Scene("trial", "Trial", 2.4, palette="ember", world="night-arena", root=root)
    s.mark("hit", 1.0)
    s.shot(0, (0, 5, 14), (0, 5, -14), 60)
    return s


def test_no_part_of_the_kit_takes_a_name_of_another():
    """The kit is many classes in one: the same name twice, also a private one, and one of them silently stops working."""
    seen = {}
    for c in kit.Scene.__mro__[1:-1]:
        for n in vars(c):
            if not n.startswith("__"):
                assert n not in seen, f"{n} is in {seen[n]} and in {c.__name__}"
                seen[n] = c.__name__
    from flame.arsenal import Arsenal
    from flame.disasters import Disasters
    from flame.heist import Heist
    from flame.reveal import Reveal
    from flame.model import Models
    from flame.real import Real
    from flame.roadside import Roadside
    from flame.breach import Breach
    from flame.station import Station
    from flame.standins import StandIns
    from flame.turned import Turned
    from flame.wrecks import Wrecks
    assert not [n for c in (Models, Real, Arsenal, Roadside, Station, Breach, Wrecks, StandIns) for n, f in vars(c).items() if not n.startswith("_") and (n not in REAL or not (f.__doc__ or "").strip())]
    assert not [n for c in (Heist, Reveal, Disasters, Turned) for n, f in vars(c).items() if not n.startswith("_") and (n not in STORY or not (f.__doc__ or "").strip())]


def test_every_block_is_tried_and_explained():
    assert sorted(BLOCKS) == sorted(CALLS)
    for n in BLOCKS:
        assert (getattr(vars(kit.Scene)[n], "__func__", vars(kit.Scene)[n]).__doc__ or "").strip(), f"{n} does not say what it is for"


@pytest.mark.parametrize("name", [*(n for n, f in CALLS.items() if f), *STORY, *(n for n, f in REAL.items() if f)])
def test_block_makes_a_valid_effect(name, demo):
    s = scene(demo.root)
    {**CALLS, **STORY, **REAL}[name](s)
    if not s.layers:
        s.light(0, 1, UP)
    s.save()
    p = Project.find(demo.root)
    bad = [d for d in validate(p.load("trial"), p) if d.severity == "error"]
    assert not bad, bad


@pytest.mark.parametrize("world, more", [("moonlit-sea", {}), ("night-arena", {"heads": 5, "wings": True, "colors": "ember", "sink": 5.0})])
def test_a_hydra_rises_roars_and_stays_in_the_picture(world, more, demo):
    s = kit.Scene("trial", "Trial", 7, palette="sea", world=world, root=demo.root)
    heads = s.hydra("beast", 0.4, 6.4, **more)
    n = more.get("heads", 3)
    assert len(heads) == n and len(set(heads)) == n
    before, up, roaring = ([s.spot(h, t) for h in heads] for t in (0.4, 2.6, 3.3))
    assert all(p[1] < 0 for p in before)  # still under water
    assert all(p[1] > 40 for p in up) and max(p[1] for p in up) == pytest.approx(78, abs=14)
    x = [p[0] for p in up]
    assert x == sorted(x) and min(b - a for a, b in zip(x, x[1:])) > 8  # from left to right, side by side
    s.roar(heads, 3.0)
    s.shot(0, (0, 4, 16), (0, 8, -40), 60)
    s.shot(3.0, (3, 3, 16), ["caster", *heads], 60)
    s.save()
    p = Project.find(demo.root)
    assert not [d for d in validate(p.load("trial"), p) if d.severity == "error"]
    shot = s._framed(s.shots[1])  # the camera aimed by itself: everything it was given is inside a 16:9 picture
    eye, look = np.array(shot.eye), np.array(shot.look)
    z = (look - eye) / np.linalg.norm(look - eye)
    right = np.cross(z, (0, 1, 0))
    right /= np.linalg.norm(right)
    tall = np.tan(np.radians(shot.fov) / 2)
    for q in [(0, 0.5, 0), (0, 6, 0), *(s.spot(h, 3.0) for h in heads)]:
        v = np.array(q) - eye
        assert v @ z > 0 and abs(v @ np.cross(right, z)) / (v @ z) < tall and abs(v @ right) / (v @ z) < tall * 16 / 9, (q, shot.fov)


def test_a_hitstop_also_stops_the_one_who_hit(demo):
    s = scene(demo.root)
    s.act([(0, "ready"), (1, "slam", "expo-out"), (2, "ready")])
    s.debris(1, AT)
    s.hitstop(1, 0.1)
    s.save()
    p = Project.find(demo.root)
    assert not [d for d in validate(p.load("trial"), p) if d.severity == "error"]
    pose = next(l for l in p.load("trial").data["layers"] if l["kind"] == "pose")
    assert pose["hold"] == [[1.035, 0.1]]


def test_a_freeze_holds_what_is_in_the_air_and_nothing_else(demo):
    from flame import choreo
    from flame.compile import compile_tier
    s = kit.Scene("trial", "Trial", 4, root=demo.root)
    man = s.victim("man", (6, 9, -20))
    s.move(man, 0.5, [(0, (0, 0, 0)), (2, (0, -8, 0))])
    s.act([(0, "ready"), (2, "push")])
    s.shot(0, (0, 5, 14), (0, 5, -14), 60)
    stones, late = s.add("debris", 0.5, None, AT, "stones", count=8, sizeRange=[1, 2], speed=[10, 20], lifetimeSeconds=[3, 3.4]), s.add("card", 1.6, 0.5, UP, "late", asset=s.asset("radial-glow"), size=4)
    s.freeze(1.0, 1.5)
    s.save()
    p = Project.find(demo.root)
    e = p.load("trial")
    assert not [d for d in validate(e, p) if d.severity == "error"]
    plan = compile_tier(e, "high", p, {})
    by = {l["id"]: l for l in plan["layers"]}
    assert by[stones]["hold"] == [[1.0, 1.5]] and "hold" not in by[late] and "hold" not in by["camera"]
    assert not [l for l in plan["layers"] if l["kind"] == "pose" and "hold" in l]  # the caster walks through it
    at = lambda t: choreo.eval_piece(by[stones]["pieces"][0], by[stones], choreo.own(by[stones], t) - by[stones]["start"])[0]
    assert np.allclose(at(1.1), at(2.4)) and not np.allclose(at(2.4), at(2.7))
    from flame.stage import Stage
    st = Stage(e.data, plan, {}, art=False)
    y = [st.binding("man", t).p[1] for t in (0.9, 1.2, 2.3, 3.0)]
    assert y[0] > y[1] == pytest.approx(y[2]) and y[3] < y[2] - 1
    ends = {x["id"]: x["t"] for x in plan["events"] if x["k"] == "end"}
    assert max(ends.values()) <= 4 + 1e-6 and ends[stones] == pytest.approx(choreo.wall(by[stones], by[stones]["finish"]))


def test_anything_breaks_into_pieces_that_fit(demo):
    from flame import breakage, forms
    m = forms.RECIPES["seal-relief"][0](assets.params_of({"recipe": "seal-relief"}), 3)
    whole = [q for q in m["parts"].values()]
    r = breakage.shatter(m["parts"], 12, 4)
    assert 8 <= len(r["pieces"]) <= 12 and r == breakage.shatter(m["parts"], 12, 4) and r != breakage.shatter(m["parts"], 12, 5)
    for q in r["pieces"]:  # closed bodies: Roblox does not draw the inside of a hollow shell
        assert q["topology"]["openEdges"] == q["topology"]["reversedEdges"] == q["topology"]["degenerateTriangles"] == 0 and q["topology"]["volume"] > 0
    area = lambda q, c=0: sum(np.linalg.norm(np.cross(np.subtract(q["vertices"][t[1][0]], q["vertices"][t[0][0]]), np.subtract(q["vertices"][t[2][0]], q["vertices"][t[0][0]]))) / 2 for t in q["triangles"][:q.get("skin")])
    assert sum(map(area, r["pieces"])) == pytest.approx(sum(map(area, whole)), rel=1e-3)  # nothing of the surface is lost or doubled
    lo, hi = np.min([q["min"] for q in whole], 0), np.max([q["max"] for q in whole], 0)
    skin = np.concatenate([np.array(q["vertices"])[np.array(q["triangles"])[:q["skin"], :, 0].ravel()] + q["center"] for q in r["pieces"]])
    assert np.allclose(skin.min(0), lo, atol=1e-3) and np.allclose(skin.max(0), hi, atol=1e-3)
    pts = np.concatenate([np.array(q["vertices"]) + q["center"] for q in r["pieces"]])
    back = 0.3 * (hi - lo).min() + 1e-3  # the backs may stick out behind a thin plate, by no more than they are thick
    assert (pts > lo - back).all() and (pts < hi + back).all()
    neat = breakage.shatter(m["parts"], 12, 4, True)  # ice and glass: straight edges, nothing lost, far fewer triangles
    assert sum(map(area, neat["pieces"])) == pytest.approx(sum(map(area, whole)), rel=1e-3) and sum(len(q["triangles"]) for q in neat["pieces"]) < sum(len(q["triangles"]) for q in r["pieces"])
    assert all(q["topology"]["openEdges"] == q["topology"]["degenerateTriangles"] == 0 for q in neat["pieces"])
    s = kit.Scene("trial", "Trial", 4, root=demo.root)
    m = Model()
    m.part("face", "#889944")
    m.box((3, 4, 0.4))
    s.shatter(2, m, UP, since=1, pieces=8, toward=(0, 5, 14))
    s.save()
    p = Project.find(demo.root)
    e = p.load("trial")
    assert not [d for d in validate(e, p) if d.severity == "error"]
    from flame.build import build_assets
    from flame.compile import compile_tier
    art = build_assets(p, e, ["high"], assets.Builder(p))["high"]
    plan = compile_tier(e, "high", p, art)
    broken = next(l for l in plan["layers"] if l["kind"] == "fracture")
    assert 6 <= len(broken["pieces"]) <= 8 and broken["start"] == pytest.approx(1)


def test_long_lists_and_stray_times_are_caught_early(demo):
    s = kit.Scene("trial", "Trial", 4, root=demo.root)
    lid = s.add("card", 3.0, None, UP, "rest", asset=s.asset("radial-glow"), size=np.float64(4))
    s.debris_storm(3.2, AT, 20, 9)
    s.save()
    e = Project.find(demo.root).load("trial")
    card = next(l for l in e.data["layers"] if l["id"] == lid)
    assert card["durationSeconds"] == pytest.approx(1, abs=0.01) and card["size"] == 4  # left open, it lasts to the end of the scene
    assert max(layer_span(l, e)[2] for l in e.data["layers"] if l["kind"] == "debris") <= 4.05


def test_the_starter_runs(demo):
    demo("make", "first-move")
    r = demo("make", "first-move")
    assert r["status"] == "ok" and r["layers"] > 50 and list(r["markers"])


def test_a_broken_script_names_the_line(demo):
    demo("make", "oops")
    f = demo.root / "effects/oops/scene.py"
    f.write_text(f.read_text().replace("s.last_face(", "s.stars("))
    r = demo("make", "oops", ok=False)
    assert "stars" in json.dumps(r) and "scene.py" in json.dumps(r) and "line" in json.dumps(r)


def test_the_guide_names_real_things():
    root = ROOT / ".claude/skills/flame"
    text = "\n".join(p.read_text() for p in [root / "SKILL.md", *sorted((root / "references").glob("*.md"))])
    for name in re.findall(r"\bs\.([a-z_]+)\(", text):
        assert hasattr(kit.Scene, name), name
    table = (root / "references/toolbox.md").read_text()
    for name in re.findall(r"`([a-z_]+)(?:\([^`]*\))?`", table.split("## Notes")[0]):
        if "_" in name:
            assert hasattr(kit.Scene, name), name
    for eid in re.findall(r"`([a-z]+-[a-z]+)`", table.split("## Notes")[0]):
        assert (ROOT / "examples/showcase/effects" / eid / "scene.py").exists() or (ROOT / "examples/library" / eid / "about.json").exists() or (paint.LIBRARY / f"{eid}.glsl").exists(), eid


def test_guide_and_painting_example(demo):
    pytest.importorskip("moderngl")
    assert "Making VFX with Flame" in demo("guide")["text"] and "sculpt" in demo("guide", "painting")["text"]
    code = re.search(r"```glsl\n(.*?)```", (ROOT / ".claude/skills/flame/references/painting.md").read_text(), re.S).group(1)
    (demo.root / "art").mkdir(exist_ok=True)
    (demo.root / "art/claw.glsl").write_text(code)
    r = demo("paint", "claw", "torn-ring")
    assert (demo.root / "build/paint/claw-torn-ring.png").exists(), r


def test_ice_holds_the_body_inside_it(demo):
    """Someone in the ice stops moving for exactly as long as the ice stands, and the ice is gone when it breaks."""
    s = kit.Scene("cold", "Cold", 4, root=demo.root)
    v = s.victim("prey", (0, 4, -20), floats=1)
    s.encase(v, 0.5, 2.0)
    d = s.data()
    assert d["preview"]["bindings"]["prey"] and next(a for a in s.actors if a["binding"] == "prey")["still"] == [[0.5, 1.5]]
    by = {l["id"]: l for l in d["layers"]}
    assert by["ice-block"]["durationSeconds"] == 1.5 and sum(l["kind"] == "fracture" for l in d["layers"]) == 6  # the ice in two layers, and the four parts of the body
    body = next(a for a in s.actors if a["binding"] == "prey")
    assert body["visible"][1] == pytest.approx(2.0, abs=0.02)  # from then on they are only pieces
    with pytest.raises(Exception, match="0.15"):
        s.encase(v, 3, 3.05)


def test_a_wrong_name_says_which_names_there_are():
    with pytest.raises(FlameError) as e:
        kit.POSES["gathr"]
    assert "gather" in str(e.value.diagnostics[0].fix) and "limp" in str(e.value.diagnostics[0].fix)
    assert kit.Scene.palette("#FF2E88").main == "#FF2E88" and len(kit.Scene.palette("#FF2E88").ramp) == 5


def test_a_mark_whose_name_ends_in_a_number_is_found():
    s = kit.Scene("marks", seconds=2.0)
    s.mark("shot-2", 1.0), s.mark("shot", 0.3)
    assert s.time("shot-2") == 1.0 and s.time("shot-2+0.5") == 1.5 and s.time("shot+0.2") == 0.5


def test_poses_bend_the_way_their_names_say():
    """Minus is forward. For months a slam leaned back and somebody who was hit fell over like a plank, because the numbers were written the other way round."""
    lean = lambda n: kit.POSES[n]["Root"]["rot"][0] + kit.POSES[n]["Waist"][0]
    assert all(lean(n) < -10 for n in ("slam", "slash-down", "push", "thrust", "brace", "struck", "crushed", "run", "gather"))
    assert all(lean(n) > 10 for n in ("lean-back", "both-up", "raise", "flung", "struggle"))
