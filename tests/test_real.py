"""The realistic side: whose words mean it, first scenes that run, models that are read, and wrecks."""
import json

import numpy as np
import pytest

from flame import craft, critic, model, realstart
from flame.glb import read
from flame.kit import Scene
from flame.project import Project, validate



@pytest.mark.parametrize("words, kind", [("make a gun flash and smoke", "guns"), ("gun effects for light medium and heavy weapons, gta style", "guns"), ("realistic car explosion for my gta 6 game", "car"), ("the car crashes and explodes", "car"), ("blow up a bank vault door with dynamite", "door"),
                                         ("realistic burnout", "burnout"), ("blow up a gas station like gta", "station"), ("realistic car crash into a wall", "crash"), ("thermite on a vault door", "cut"), ("cut open a safe with a laser", "cut"), ("smash a shop window, gta", "window"), ("grenade explosion", "thrown"), ("rpg hits a wall", "rocket"), ("rpg shot at a car, gta style", "rocket"), ("molotov and flashbang", "thrown"), ("make a rocket punch", None), ("fire hydrant bursts", "hydrant"), ("nitro flames on my car", "nitro"), ("police lights", "police"), ("helicopter lands, realistic", "chopper"), ("blow up an atm", "atm"), ("realistic car scraping sparks", "scrape"), ("police car explosion gta", "car"), ("bullet hits on glass and wood", "hits"), ("a realistic car on fire", "fire"), ("a huge explosion", None), ("anime car explosion", None), ("a fire sword attack", None),
                                         ("teleport effect for my rpg", None), ("rpg game level up", None), ("he shoots a fire ball", None), ("make a car burnout", None), ("a dragon breathes fire", None)])
def test_whose_words_mean_the_realistic_side(words, kind):
    assert realstart.wants(words) == kind
    assert craft.heard(words).get("real") == kind


@pytest.mark.parametrize("words", ["light medium and heavy gun flashes", "car explosion like gta", "blow up a bank vault door with dynamite", "realistic burnout at night", "gas station explosion like gta", "realistic car crash", "cut open a safe with a laser", "smash a shop window like gta", "grenade explosion", "rpg hits a car", "broken hydrant", "nitro and backfire", "police lights", "realistic helicopter dust", "money flies out of an atm", "realistic car scraping sparks", "molotov, smoke grenade and flashbang for my gta game", "bullet hits on metal, glass, dirt and water", "a realistic car on fire"])
def test_a_realistic_first_scene_runs_and_answers_its_words(words, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "flame.json").write_text('{"flameProject": 1}')
    text = craft.starter("t", "T", words)
    exec(compile(text, "scene", "exec"), {})
    p = Project.find(tmp_path)
    eff = p.load("t")
    assert not [q for q in validate(eff, p) if q.severity == "error"]
    rows = craft.check(eff.data, {a["id"] for a in eff.data["assets"] if "flipbook" in a["recipe"]}, eff.markers, text)
    bad = [r["what"] for r in rows if not r["has"] and "their own model" not in r["what"]]
    assert not bad, bad
    assert not eff.data["preview"].get("character")  # nobody stands in a scene that is about a thing
    assert "ink" not in json.dumps([l["id"] for l in eff.data["layers"]])


def test_their_models_are_found_by_name(tmp_path, monkeypatch):
    (tmp_path / "models").mkdir()
    (tmp_path / "art").mkdir()
    (tmp_path / "art/stand-in-rifle.glb").write_bytes(b"")
    (tmp_path / "models/Old_Rifle.glb").write_bytes(b"")
    assert realstart.found("rifle", tmp_path) == "models/Old_Rifle.glb"
    assert realstart.found("rifle", tmp_path / "art") is None
    assert realstart.found("sniper", tmp_path) is None


@pytest.fixture
def own(tmp_path):
    """A project with a model in it: Flame's own stand-in, saved as a buyer would save theirs."""
    (tmp_path / "flame.json").write_text('{"flameProject": 1}')
    s = Scene("own", "Own", 2, root=tmp_path, world="city-day")
    s.stand_in_vault_door((0, 0, -20))
    return tmp_path, sorted((tmp_path / "art").rglob("stand-in-door-leaf*.glb"))[0]


def test_a_model_is_read_placed_and_wrecked(own):
    root, f = own
    read(f)
    s = Scene("t", "T", 3, root=root, world="city-day")
    door = s.model(str(f), (0, 0, -20), height=10)
    names = [n for n, _, _ in s._part_box(door, ".")]
    assert {"leaf", "bolts", "wheel"} <= {w for n in names for w in ("leaf", "bolts", "wheel") if w in n}
    x, y, z = s.face(door)
    assert abs(x) < 0.1 and 4 < y < 6 and z > -20
    m = s.door_blown(0.5, door, leaf=("leaf", "bolts", "wheel"))
    assert 0.6 < m["down"] < 2.5 and m["lies"][2] > -20  # toward whoever stands before it
    s.save()
    p = Project.find(root)
    eff = p.load("t")
    assert not [q for q in validate(eff, p) if q.severity == "error"]
    assert any(l["kind"] == "wreck" and l["loose"] for l in eff.data["layers"])


def test_bent_metal_stays_closed():
    V = np.zeros((6, 8))
    V[:, :3] = [(0, 0, 0), (4, 0, 0), (4, 3, 0), (0, 0, 0), (4, 3, 0), (0, 3, 0)]
    V[:, 5] = 1
    out = model.dented(V, {"low": [0, 0, -4], "high": [4, 3, 4]}, 1.0, (0, 0, 0), 2)
    at = {}
    for a in out:
        at.setdefault(tuple(np.round(a[6:8], 3)), []).append(a)
    assert len(out) == 24 and np.abs(out[:, :3]).max() < 9 and np.allclose(np.linalg.norm(out[:, 3:6], axis=1), 1, atol=1e-3)
    assert np.allclose(model.dented(V, {"low": [0, 0, -4], "high": [4, 3, 4]}, 1.0, (0, 0, 0), 2), out)


def test_a_crash_folds_only_the_side_that_struck():
    r = np.random.default_rng(1)
    lo, hi = np.array([-3.0, 0, -8.0]), np.array([3.0, 4.5, 8.0])
    P = r.uniform(lo, hi, (4000, 3))
    out = model.crushed(P, lo, hi, [0, 0, 1, 0.2, 0.0])
    back = P[:, 2] > 1.2
    assert np.allclose(out[back], P[back])  # past the zone nothing moves
    face = P[:, 2] < -7.8
    assert out[face, 2].min() > -8.0 + 0.8 * 0.2 * 16 - 0.6 and np.abs(out - P).max() < 0.45 * 16
    skew = model.crushed(P, lo, hi, [0, 0, 1, 0.2, 0.8])
    left, right = face & (P[:, 0] < -2), face & (P[:, 0] > 2)
    assert abs(skew[right, 2].mean() - skew[left, 2].mean()) > 2  # deeper on one side


def test_the_critic_judges_footage_as_footage():
    d, m = {"request": {"prompt": "gun flash"}}, {"seconds": 3.0}
    real, drawn = critic._brief(d, m, [], [], [], real=True), critic._brief(d, m, [], [], [])
    assert "It must look REAL" in real and "caster" not in real and "caster" in drawn


def _box(low, high):
    lo, hi = np.array(low, float), np.array(high, float)
    c = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)]) * (hi - lo) + lo
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.hstack([c[[i for a, b, d, e in quads for i in (a, b, d, a, d, e)]], np.zeros((36, 5))]).astype(np.float32)


def test_the_blades_of_a_helicopter_are_found_by_their_shape():
    parts = {"cabin": _box((0, 0, -1), (4, 3, 1)), "boom": _box((3, 1.4, -0.2), (12, 2, 0.2)), "blade": _box((2.2, 3.6, -0.2), (8, 3.65, 0.2)), "other": _box((-4, 3.6, -0.2), (1.8, 3.65, 0.2)), "small": _box((11.6, 1.6, 0.3), (11.9, 3.0, 0.34))}
    V = np.vstack(list(parts.values()))  # everything in one part, as most files are
    assert len(set(model.islands(V[:, :3]))) == 5
    pieces, arrays = model._rotors([{"name": "all", "material": 0, "low": V[:, :3].min(0).tolist(), "high": V[:, :3].max(0).tolist(), "triangles": len(V) // 3}], {"p0": V})
    assert {p["name"]: p["triangles"] for p in pieces} == {"all": 24, "all/flame-rotor": 24, "all/flame-tail-rotor": 12}
    assert sum(len(a) for a in arrays.values()) == len(V)


def test_somebody_holds_the_gun_and_his_hands_go_with_the_kick():
    from flame import motion
    from flame.kit import Scene
    from flame.xform import CF, euler_yxz
    s = Scene("held", "Held", 3)
    g = s.stand_in_gun("rifle", (0, 4.4, -10))
    s.gunfire(0.5, g, "rifle", shots=2, rate=4)
    s.gunfire(1.6, g, "rifle", shots=1, hits=False)  # a second burst kicks as well
    a = next(q for q in s.actors if q["binding"] == "shooter-gun")
    h = s._shooters["gun"]
    root = CF(tuple(h["root"]), euler_yxz((0, h["yaw"], 0)))
    hand = lambda pose: motion.forward({j: CF((0, 0, 0), euler_yxz(r)) for j, r in pose.items()}, root=root)[1]["RightWrist"].p
    assert np.linalg.norm(hand(a["pose"]) - (h["g"] + h["grip"])) < 0.12
    moved = [np.linalg.norm(hand(p) - hand(a["pose"])) for t, p, _ in a["acts"] if 0.5 < t < 0.6]
    assert max(moved) > 0.08
    assert any(t > 1.6 for t, *_ in a["acts"])


def test_the_camera_never_races_after_a_cut(tmp_path):
    from flame.core import FlameError
    from flame.kit import Scene
    s = Scene("cam", "Cam", 3)
    s.shot(0, (0, 3, 10), (0, 3, 0))
    s.shot(1.0, (2, 3, 10), (0, 3, 0))
    s.cut(1.0, (30, 3, 0), (0, 3, 0))  # the end of a view and the cut at the same second: the view ends just before
    s._camera()
    s.shot(1.05, (0, 3, 10), (0, 3, 0))
    with pytest.raises(FlameError, match="race"):
        s._camera()


def test_a_layer_can_be_changed_in_the_script():
    from flame.core import FlameError
    from flame.kit import Scene
    s = Scene("w", "W", 5)
    s.real_explosion(0.5, (0, 3, -20), 18)
    names = s.change("smoke-column", glow=0.4)
    assert names and all(l["glow"] == 0.4 for l in s.layers if l["id"] in names)
    with pytest.raises(FlameError, match="Nothing in this scene is called"):
        s.change("no-such-thing", glow=1)
    s.point("wreck")
    a, b = (s.add("card", 1, 1, (0, 0, 0), "thing", asset=s.glow_art, size=[1, 1]) for _ in range(2))
    assert s.change("thing", only=True, opacity=0.5) == [a] and s.change("thing", opacity=0.5) == [a, b]


def test_the_smoke_of_a_shot_is_a_cloud_that_stays_where_it_was_born():
    from flame.kit import Scene
    s = Scene("w", "W", 5)
    s.gunfire(0.5, (0, 4, 0), "rifle", shots=4, rate=10)
    gas = [l for l in s.layers if l["id"].startswith("gas")]
    assert gas and all(l["space"] == "world" and (l.get("axial") or l.get("faceCamera")) and "lit" in l for l in gas)  # along the barrel, or the same cloud from its end
    gas = [l for l in gas if l.get("axial")]
    first = [l for l in gas if l["startMarker"] == gas[0]["startMarker"] and l["offsetSeconds"] == gas[0]["offsetSeconds"]] if "startMarker" in gas[0] else gas[:4]
    assert len(first) == 3  # the sheet of the round fist is left out; the others all begin with the shot, however late they are seen
    ends = sorted(l["opacity"][-1][0] for l in first)
    begins = sorted(next(k[0] for k in l["opacity"] if k[1] > 0) for l in first)
    assert begins[1:] == pytest.approx(ends[:-1], abs=0.002)  # one takes over from the other, without a gap


def test_another_light_over_the_street_leaves_the_street():
    from flame.kit import Scene
    s = Scene("w", "W", 5)
    s.street("golden")
    road = s.set["floor"]
    s.world("game", fog={"density": 0.004})
    assert s.set["floor"] == road and road["kind"] == "asphalt" and s.set["fog"]["density"] == 0.004
    s.world("dusk")
    assert s.set["floor"]["kind"] == "asphalt"


def test_a_panel_that_flies_off_is_stiff_with_one_crease():
    import numpy as np
    from flame import model
    g = np.linspace(-1, 1, 9)
    quad = [(a, b) for i in range(8) for j in range(8) for a, b in ((g[i], g[j]), (g[i + 1], g[j]), (g[i + 1], g[j + 1]), (g[i], g[j]), (g[i + 1], g[j + 1]), (g[i], g[j + 1]))]
    V = np.array([(2 * a, 0.02 * a * b, b, 0, 1, 0, 0, 0) for a, b in quad], float)
    info = {"low": [-3, -1, -8], "high": [3, 3, 8]}
    out = model.dented(V, info, 0.0, (0, 0, 0), 3, None, 34.0, box=V[:, :3])
    N = out[:, 3:6] / np.linalg.norm(out[:, 3:6], axis=1, keepdims=True)
    turned = np.degrees(np.arccos(np.clip(np.abs(N[:, 1]), 0, 1)))
    assert (turned < 3).mean() > 0.2 and ((turned > 30) & (turned < 38)).mean() > 0.2 and ((turned < 3) | ((turned > 30) & (turned < 38))).mean() > 0.9


def test_dust_of_a_hit_can_be_doubled_and_no_hole_is_like_the_next():
    from flame.kit import Scene
    s = Scene("w", "W", 5)
    for i in range(5):
        s.bullet_hit(0.5 + 0.1 * i, (i, 4, -20), (0, 0, 1), "brick", dust=2.0, color="#7A3B2C")
    dust = [l for l in s.layers if l["id"].startswith("bullet-dust")]
    dust += [l for l in s.layers if l["id"].startswith("gas")]
    assert dust and all(k[1] <= 1 for l in dust for k in l["opacity"])
    holes = [tuple(l["size"]) for l in s.layers if l["id"].startswith("bullet-hole")]
    assert len(set(holes)) == 5


def test_a_film_cannot_be_longer_than_its_scene_and_the_lens_finds_a_car():
    from flame.core import FlameError
    from flame.kit import Scene
    s = Scene("w", "W", 5)
    car = s.stand_in_car(where=(3, 0, -26))
    s.focus(0, car)
    s.headlights(-0.4, 3, car)
    assert min(l.get("offsetSeconds", 0) for l in s.layers) >= 0
    with pytest.raises(FlameError, match="cannot go on"):
        s.end_film(6)


def test_a_flame_has_a_torn_foot():
    import numpy as np
    from flame import blaze
    plate = np.ones((64, 64, 4), np.float32)
    q = blaze.rooted(plate, 3, 16)
    assert q[-1, :, 3].max() < 0.2 and q[20:30, 20:40, 3].min() > 0.99
    assert np.allclose(blaze.rooted(plate, 0, 16), blaze.rooted(plate, 16, 16), atol=1e-5)  # it repeats without a jump


def test_every_sheet_of_a_cloud_has_the_size_of_the_cloud():
    s = Scene("w", "W", 5)
    for i in range(6):
        s.bullet_hit(0.5 + 0.2 * i, (i, 4, -20), (0, 0, 1), "concrete", size=0.8 + 0.2 * i)
    gas = [l for l in s.layers if l["id"].startswith("gas")]
    by = {}
    for l in gas:
        by.setdefault((l.get("offsetSeconds", 0), json.dumps(l["size"])), set()).add(l["durationSeconds"])
    assert gas and all(len(q) == 1 for q in by.values())  # else its curves are cut at another moment and it jumps
    assert all(b[1][0] >= a[1][0] for l in gas for a, b in zip(l["size"], l["size"][1:]))  # it only grows
    assert len({l["asset"] for l in gas}) <= 4  # one cloud, stored once, however long it lives


@pytest.mark.parametrize("way", [0, 90])
def test_a_blown_up_car_strikes_with_its_tail_and_feels_the_next_blast(way):
    from flame.xform import euler_yxz
    s = Scene("w", "W", 7)
    car = s.stand_in_car(where=(3, 0, -26))
    car = {**car, **{q: tuple(euler_yxz((0, way, 0)) @ np.array(car.get(q, (0, 0, z)), float)) for q, z in (("hood", -1), ("tail", 1))}}
    m = s.car_explodes(1, car, burns=False)
    l = next(q for q in s.layers if q["kind"] == "wreck")
    nose = np.array(car["hood"]) - car["tail"]
    nose = nose * (1, 0, 1) / np.linalg.norm(nose * (1, 0, 1))
    at = lambda q: min(l["turn"], key=lambda k: abs(k[0] - q))[1]
    air = (m["up"] + m["down"]) / 2 - 1
    assert (euler_yxz(at(air)) @ nose)[1] > 0.05  # the nose is up while it falls
    n = len(l["move"])
    s.real_explosion(4, (3, 1, -20), 10, floor=0)
    assert len(l["move"]) > n and max(k[1][1] for k in l["move"][n:]) > l["move"][n - 1][1][1] + 0.2


def test_the_help_knows_what_others_call_a_thing():
    import flame.cli_fx  # noqa: F401  (the commands register themselves)
    from flame import cli_eyes, kit
    blocks = {n for c in kit.Scene.__mro__ for n in vars(c)}
    assert not [q for names in cli_eyes.SAID.values() for q in names.split() if q not in blocks]


def test_simulated_smoke_leaves_the_barrel_and_opens():
    from flame import boil
    early, late = boil.shot(3, 32, [0.05, 0.6])
    where = lambda D: np.flatnonzero(D.max((1, 2)) > 0.1)
    assert where(late[1].astype(float))[-1] > where(early[1].astype(float))[-1]  # it goes away from the muzzle
    c, a = boil.march(late, boil.grain(32, 1), 24, (-0.82, 0.10, 1.8), light=(-0.2, 0.95, 0.25))
    pic = boil.picture(c, a)
    assert pic.shape == (24, 24, 4) and pic[..., 3].max() > 20 and not pic[0, :, 3].any()  # nothing is cut off at the edge of its picture


def test_the_sheets_that_ship_age_from_fire_to_soot():
    from flame import blaze
    for seed in blaze.BIG["fuel"]:
        info = blaze.big_info("fuel", seed)
        assert len(info) == 36 and all(b["at"] > a["at"] and b["wide"] >= a["wide"] - 1e-6 for a, b in zip(info, info[1:]))
        first, last = (np.asarray(blaze.big_sheet("fuel", seed, part), float) for part in (0, 3))
        hue = lambda q: (q[..., 0] - q[..., 2])[q[..., 3] > 128].mean()
        assert hue(first) > 60 > 15 > hue(last)


def test_a_burnt_wheel_is_a_rim_that_still_sits_on_its_axle():
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    ring = lambda R, x, z: np.stack([np.full(40, x), 1 + R * np.cos(a), z + R * np.sin(a)], 1)
    wheels = np.vstack([ring(R, x + d, z) for x in (-3, 3) for z in (-5, 5) for R in (0.5, 1.0) for d in (-0.2, 0.2)]).astype(np.float32)
    out = model.tyres_gone([("rubber", wheels)])[0][1]
    assert np.allclose(out[:, 0], wheels[:, 0])  # as wide as before
    for x in (-3, 3):
        for z in (-5, 5):
            s = (np.abs(wheels[:, 0] - x) < 1) & (np.abs(wheels[:, 2] - z) < 2)
            far = np.hypot(out[s][:, 1] - 1, out[s][:, 2] - z)
            assert 0.45 < far.min() < 0.55 and 0.75 < far.max() < 0.88


def test_a_shell_case_comes_to_rest_lying():
    from flame import choreo
    from flame.xform import axis_angle
    for spin in (3.0, 11.0, 25.0):
        p = {"o": [0, 4, 0], "v": [6, 5, 0], "a": [0.6, 0.5, 0.6], "w": spin, "l": 5.0, "d": 0.0, "s": [0.1, 0.4, 0.1]}
        b = choreo.settle(p, -60, 0.1, 0.0, None, "long")
        assert b and abs((axis_angle(p["a"], b[-1][7]) @ np.array([0, 1.0, 0]))[1]) < 0.02


def test_chips_from_a_named_wall_fall_to_the_ground():
    s = Scene("w", "W", 5)
    s.point("wall-1", at=(4, 6.5, -20))
    s.bullet_hit(1.0, "wall-1", (0, 0, 1), "concrete")
    s.debris(2.0, ("wall-1", (0, 1.0, 0)), 5)
    s.debris(2.5, (4, 6.5, -20), 5)
    high = {"wall-1": 6.5}
    for l in (q for q in s.layers if q["kind"] == "debris"):
        assert abs(high.get(l["binding"], 0) + l.get("offset", [0, 0, 0])[1] + l["floor"]) < 0.02, l["id"]


def test_behind_a_lost_wheel_is_a_flat_disc():
    wheel, axle = _box((-1.0, 0, 0), (-0.4, 2, 2)), _box((-1.1, 0.7, 0.7), (0.5, 1.3, 1.3))
    info = {"low": [-1, 0, 0], "high": [5, 3, 10], "materials": [{"name": "steel"}], "pieces": [{"name": "wheel-fl", "material": 0}, {"name": "body", "material": 0}]}
    out = model.hubs(info, {"p0": wheel, "p1": axle}, [(0, axle)])[0][1]
    assert out[:, 0].min() > -0.80 and np.allclose(out[out[:, 0] > 0.4], axle[axle[:, 0] > 0.4])


def test_what_lies_on_the_ground_stands_on_three_points():
    from flame import model
    from flame.xform import euler_yxz
    box = np.array([[x, y, z] for x in (-2, 2) for y in (0, 3) for z in (-5, 5)], float)
    x, z, low = model.rests(box, (0, 1, 0))
    assert abs(x) < 1e-6 and abs(z) < 1e-6 and abs(low) < 1e-6
    legs = np.array([[-2, 0, -5], [2, 0, -5], [-2, 0, 5], [2, 0.6, 5], [0, 4, 0]], float)  # one leg is short and the weight is over it
    x, z, low = model.rests(legs, (1.0, 1, 2.5))
    P = legs @ euler_yxz((x, 0, z)).T + (0, low, 0)
    assert abs(P[:, 1].min()) < 0.02 and (np.abs(P[:, 1]) < 0.03).sum() == 3 and abs(P[3, 1]) < 0.03


def test_a_light_can_throw_shadows():
    s = Scene("l", "L", 2)
    s.light(0.1, 1, (0, 3, 0), shadows=True)
    s.light(0.1, 1, (0, 3, 0))
    assert [bool(l.get("shadows")) for l in s.layers if l["kind"] == "light"] == [True, False]
    s = Scene("g", "G", 2)
    s.gunfire(0.5, s.stand_in_gun("rifle"), "rifle")
    assert any(l["kind"] == "light" and l.get("shadows") for l in s.layers)


def test_smoke_of_a_shot_is_behind_the_gun_and_seen_from_its_end():
    s = Scene("g", "G", 3)
    s.gunfire(0.5, s.stand_in_gun("sniper"), "sniper")
    gas = [l for l in s.layers if l["id"].startswith("gas")]
    assert gas and all(l["zOffset"] < 0 for l in gas)
    assert any(l.get("faceCamera") for l in gas) and any(l.get("axial") for l in gas)
    assert any(l["id"].startswith("muzzle-flash-out") for l in s.layers)


def test_their_city_is_one_file_and_its_road_is_the_ground(tmp_path):
    from flame.sculpt import Model
    m = Model()
    m.part("road").box((100, 2, 100), (0, 5, 0))  # its top is at 6, its foot at 4
    m.part("house").box((20, 30, 20), (35, 21, 35))
    (tmp_path / "flame.json").write_text('{"flameProject": 1}')
    s = Scene("c", "C", 2, root=tmp_path)
    s.sculpt("city", m)
    s.town(next((tmp_path / "art").rglob("city*.glb")), 200, "night", at=(-20, 10), lamps=[(4, 20, 0)])
    p = s.props[-1]
    assert abs(p["scale"] - 2) < 1e-6 and np.allclose(p["offset"], (20, -12, -10), atol=1e-3)
    assert s.set["lamps"] and not s._given


def test_guns_take_turns_in_the_picture(own):
    root, f = own
    s = Scene("t", "T", 6, root=root)
    a = s.model(str(f), (0, 4, 0), length=3, shown=(0, 2))
    b = s.model(str(f), (0, 4, 9), length=3, name="b")
    assert [q.get("visible") for q in s.props if q["binding"] in (a, b)] == [[0, 2], None]


def test_a_shot_sits_on_the_metal_and_goes_with_the_wreck(own):
    root, f = own
    s = Scene("t", "T", 4, root=root, world="city-day")
    door = s.model(str(f), (0, 0, -20), height=10)
    (name, off), n = s.surface(door, (1, 5, 0), (1, 5, -40))
    front = -20 + off[2]
    assert name == door and -22 < front < -17 and abs(np.linalg.norm(n) - 1) < 1e-3
    assert s.surface(door, (30, 5, 0), (30, 5, -40)) is None
    gun = s.stand_in_gun("rifle", (0, 4.4, 0))
    s.gunfire(0.5, gun, "rifle", shots=2, rate=4, target=(0, 5, -20), made="metal")
    marks = [l for l in s.layers if "hole" in l["id"]]
    assert marks
    s.wreck(1.5, door)
    assert all(s.time(l["startMarker"]) + l.get("offsetSeconds", 0) + l["durationSeconds"] <= 1.55 for l in marks)
