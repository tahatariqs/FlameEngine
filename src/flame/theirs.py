"""The buyer's own models in the preview. `flame game <place>` keeps where every part of their map stands; `s.theirs("DragonEgg", place)` and `s.their_map(...)` build stand-ins out of it, so that a film shows the
egg, the shop and the bases they really have. They are for looking only: nothing of it is written into the effect that ships, the game puts its own model at the named place."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np

from .core import FlameError

FILE = "art/theirs.json"
MOST = 6000  # parts that are kept of one map
SHOWN = 900  # parts of the map that are drawn round a place
TURNS = [np.array(v, float) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1))]


def basic(k: int) -> np.ndarray:
    """One of the 24 straight turns a file names by a number."""
    x, y = TURNS[(k - 1) // 6 % 6], TURNS[(k - 1) % 6]
    return np.stack([x, y, np.cross(x, y)], 1)


def pieces(things: list[dict], solids) -> list[list]:
    """[model, name, kind, size, colour, material, place, turn], one for every part one can see."""
    out = []
    for x in things:
        if x["class"] not in solids or x.get("Transparency", 0) > 0.6 or "CFrame" not in x:
            continue
        up, owner = x.get("parent"), None
        while up:  # the outermost model it belongs to; people are left out, they are shown dressed
            if up.get("class") == "Model":
                owner = up.get("Name")
            up = up.get("parent")
        kind = "wedge" if "Wedge" in x["class"] else {0: "ball", 2: "cylinder"}.get(x.get("shape", x.get("Shape", 1)), "box") if x["class"] == "Part" else "box"
        size = x.get("size") or x.get("Size") or (4, 1, 2)
        p, r = x["CFrame"]
        if all(math.isfinite(v) for v in (*size, *p)):
            out.append([owner, x.get("Name", ""), kind, [round(float(v), 3) for v in size], x.get("Color3uint8") or x.get("Color") or "#A3A2A5", int(x.get("Material", 256)), [round(float(v), 3) for v in p], [round(float(v), 4) for v in np.asarray(r).ravel()]])
    if len(out) > MOST:  # the large ones say most about a map, and what has a name may be asked for
        big = sorted(range(len(out)), key=lambda i: -sorted(out[i][3])[1] * sorted(out[i][3])[2])
        stay = set(big[:MOST // 2]) | set([i for i in big if out[i][0]][:MOST // 2])
        out = [q for i, q in enumerate(out) if i in stay]
    return out


def keep(root, rows: list | None) -> None:
    f = Path(root) / FILE
    if rows:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(rows, separators=(",", ":")), "utf-8")
    elif f.is_file():
        f.unlink()


def load(root) -> list[list]:
    f = Path(root) / FILE
    try:
        return json.loads(f.read_text("utf-8")) if f.is_file() else []
    except ValueError:
        return []


def same(a, b) -> bool:
    plain = lambda q: re.sub(r"[^a-z0-9]", "", str(q or "").lower())
    return plain(a) == plain(b)


def find(root, name: str) -> list[list]:
    """The parts of one of their models: the first of that name, or a single part that is called so."""
    rows = load(root)
    if not rows:
        raise FlameError("Nothing of their map is known.", "no-game", fix="flame game <their place file> first. No file? Build a stand-in with s.sculpt, in the colours and shapes of theirs.")
    got = [q for q in rows if same(q[0], name)]
    if not got:
        got = [q for q in rows if same(q[1], name)][:1]
    if not got:
        have = list(dict.fromkeys(q[0] for q in rows if q[0]))
        raise FlameError(f"They have no model called '{name}'.", "unknown-model", fix="Theirs: " + (", ".join(have[:24]) or "no named models") + ".")
    if len(got) > 1:  # several of one name stand apart: take what hangs together with the first part
        P, S = np.array([q[6] for q in got]), np.array([np.linalg.norm(q[3]) / 2 for q in got])
        near, new = {0}, [0]
        while new:
            i = new.pop()
            for j in np.nonzero(np.linalg.norm(P - P[i], axis=1) < (S + S[i]) * 1.1 + 1)[0]:
                if int(j) not in near:
                    near.add(int(j))
                    new.append(int(j))
        if len(near) >= 0.2 * len(got):
            got = [got[i] for i in sorted(near)]
    return got


def reach(rows) -> tuple[np.ndarray, np.ndarray]:
    """The box round some parts: its lowest and its highest corner."""
    lo, hi = [], []
    for q in rows:
        half = np.abs(np.array(q[7]).reshape(3, 3)) @ (np.array(q[3]) / 2)
        lo.append(np.array(q[6]) - half)
        hi.append(np.array(q[6]) + half)
    return np.min(lo, axis=0), np.max(hi, axis=0)


def model(rows, middle):
    """A `sculpt.Model` of some of their parts, `middle` moved to nothing."""
    from .sculpt import Model
    from .xform import euler_of
    m = Model(1)
    for i, (_, _, kind, size, color, _, at, turn) in enumerate(rows):
        with m.place(at=tuple(np.array(at) - middle), turn=tuple(euler_of(np.array(turn).reshape(3, 3)))):
            m.part(f"c{color[1:].lower()}", color)
            x, y, z = size
            if kind == "ball":
                r = min(size) / 2
                a = np.linspace(-math.pi / 2, math.pi / 2, 9)
                m.revolve([(max(0.0, r * math.cos(q)), r * math.sin(q)) for q in a], around=14)
            elif kind == "cylinder":  # lies along X
                with m.place(turn=(0, 0, 90)):
                    m.revolve([(0.0, -x / 2), (min(y, z) / 2, -x / 2), (min(y, z) / 2, x / 2), (0.0, x / 2)], around=18, smooth=False)
            elif kind == "wedge":
                a, b, c = x / 2, y / 2, z / 2
                P = lambda *q: [np.array(v, float) for v in q]
                uv = [(0, 1), (1, 1), (1, 0), (0, 0)]
                m._sink.poly(P((-a, -b, c), (-a, -b, -c), (a, -b, -c), (a, -b, c)), uv)
                m._sink.poly(P((-a, -b, c), (a, -b, c), (a, b, c), (-a, b, c)), uv)
                m._sink.poly(P((-a, b, c), (a, b, c), (a, -b, -c), (-a, -b, -c)), uv)
                m._sink.poly(P((a, -b, c), (a, -b, -c), (a, b, c)), uv[:3])
                m._sink.poly(P((-a, -b, -c), (-a, -b, c), (-a, b, c)), uv[:3])
            else:
                m.box((x, y, z))
    return m


def _open(rows, flat, need=11.0) -> np.ndarray:
    """The free spot nearest to the middle of their map, on its ground: somebody who stands there stands in nothing."""
    ground = max((q[6][1] + q[3][1] / 2 for q in rows if flat(q)), default=0.0)
    solid = [(np.array(q[6])[[0, 2]], (np.abs(np.array(q[7]).reshape(3, 3)) @ (np.array(q[3]) / 2))[[0, 2]]) for q in rows if not flat(q) and q[6][1] + q[3][1] / 2 > ground + 0.5]
    if not solid:
        return np.array([0.0, ground, 0.0])
    P, H = (np.array(v) for v in zip(*solid))
    spots = sorted(((x, z) for x in range(-120, 121, 6) for z in range(-120, 121, 6)), key=lambda p: p[0] ** 2 + p[1] ** 2)
    room = lambda p: float(np.hypot(*np.maximum(np.abs(P - p) - H, 0).T).min())
    x, z = next((p for p in spots if room(p) >= need), None) or max(spots, key=room)
    return np.array([float(x), ground, float(z)])


class Theirs:
    """Mixed into `flame.kit.Scene`."""

    def _material(self, rows) -> str:
        from collections import Counter
        from .game import MATERIALS
        from .schema import SURFACE
        name = MATERIALS.get(Counter(q[5] for q in rows).most_common(1)[0][0], "Plastic")
        return name if name in SURFACE["material"]["enum"] else "SmoothPlastic"

    def theirs(self, name: str, where=None, turn=0.0, size=1.0, id=None) -> str:
        """ONE OF THE BUYER'S OWN MODELS in the film: `egg = s.theirs("DragonEgg", (0, 0, -20))`. It looks like the one in their map (parts exactly, meshes as boxes), stands with its foot at `where` and may be
        carried by `s.move(egg, ...)`. Only the preview draws it; in the game their own model goes to that place. `flame game <their place>` must have read the map; `flame game` lists the names."""
        rows = find(self.root, name)
        lo, hi = reach(rows)
        foot = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
        id = id or self._name(re.sub(r"[^a-z0-9]+", "-", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", name).lower()).strip("-") or "theirs")
        self.point(id, where or (0, 0, 0), kind="prop", label=f"Your own {name}: give it this place")
        a = self.sculpt(f"theirs-{id}", model(rows, foot))
        self._as_built(a)
        self.__dict__.setdefault("_whose", {})[id] = name
        self.props.append({"asset": a, "scale": size, "binding": id, "rotation": [0, turn, 0], "material": self._material(rows)})
        return id

    def their_map(self, around: str | None = None, at=None, within=130, without=(), turn=0.0, clear=0.0) -> None:
        """THEIR MAP round the scene, for the preview: everything that stands within `within` studs of their model `around` (else round the free spot nearest to the middle of the map, for somebody who stands at (0, 0, -20)), placed so that this model would stand at `at`. The model itself is
        left out, bring it with `s.theirs`; so is what `without` names. `around` may also be the place `s.theirs` or `s.treasure` gave. `clear` = studs round it that stay empty, for a beast that needs the room. Without a known map it does nothing. The great floor under everything is `world="game"`."""
        rows = load(self.root)
        if not rows:  # no map is known: there is nothing to show
            return
        around = self.__dict__.get("_whose", {}).get(around, around)
        if around and around in {b["id"] for b in self.bindings} and not any(same(q[0], around) or same(q[1], around) for q in rows):
            around = None  # a thing Flame made: the middle of their map will do
        lo, hi = reach(find(self.root, around)) if around else (np.zeros(3), np.zeros(3))
        mid = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
        flat = lambda q: q[3][1] < 6 and min(q[3][0], q[3][2]) > 180  # the baseplate
        if not around:
            mid = _open(rows, flat)
        at = at if at is not None else (0, 0, 0) if around else (0, 0, -20)  # the middle of a first scene

        def far(q):
            half = np.abs(np.array(q[7]).reshape(3, 3)) @ (np.array(q[3]) / 2)
            gap = np.maximum(np.abs(np.array(q[6]) - mid) - half, 0)
            return float(np.hypot(gap[0], gap[2]))
        got = sorted(((far(q), i) for i, q in enumerate(rows) if not flat(q) and not (around and (same(q[0], around) or same(q[1], around))) and not any(same(q[0], w) or same(q[1], w) for w in without)))
        rows = [rows[i] for d, i in got[:SHOWN] if clear <= d < within]
        if rows:
            a = self.sculpt("their-map", model(rows, mid))
            self._as_built(a)
            self.props.append({"asset": a, "scale": 1.0, "position": [round(float(v), 3) for v in at], "rotation": [0, turn, 0], "material": self._material(rows)})

    def _as_built(self, asset: str) -> str:
        """This mesh is already in the style of the game: nothing makes cubes or facets out of it."""
        next(v for v in self.assets.values() if v["id"] == asset)["brush"] = {}
        return asset
