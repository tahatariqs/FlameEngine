"""Things made by Flame to judge a realistic effect on when the buyer has no model: guns, a vault door, a bundle of dynamite. For the preview and the film only; the game puts its own in their place."""
from __future__ import annotations

from .sculpt import Model

STEEL, DARK, GRIP, WOOD = "#3A3D42", "#1C1E22", "#17171A", "#6A4228"


def _rod(m, z0, z1, r, y=0.0, x=0.0, around=16):
    with m.place((x, y, 0), (-90, 0, 0)):
        m.revolve([(0, z0), (r, z0), (r, z1), (0, z1)], around, False)


def _grip(m, z, y, long, deep=0.26, wide=0.15, lean=16):
    with m.place((0, y, z), (-lean, 0, 0)):
        m.box((wide, long, deep), (0, -long / 2, 0))


def gun(kind: str) -> tuple[Model, tuple, tuple, float]:
    """(model, muzzle, port, length): the barrel toward -Z, in studs."""
    m = Model(3)
    if kind in ("pistol", "silenced"):
        m.part("slide", STEEL).box((0.17, 0.20, 1.10), (0, 0.10, -0.10))
        for i in range(6):
            m.box((0.178, 0.16, 0.022), (0, 0.10, 0.24 + i * 0.045))
        m.box((0.03, 0.05, 0.06), (0, 0.225, -0.58)).box((0.10, 0.05, 0.05), (0, 0.225, 0.40))
        m.part("frame", DARK).box((0.155, 0.13, 0.92), (0, -0.06, -0.06)).box((0.04, 0.02, 0.32), (0, -0.27, 0.02)).box((0.04, 0.20, 0.02), (0, -0.18, -0.14))
        _rod(m, 0.62, 0.68, 0.055, 0.10)
        m.part("grip", GRIP)
        _grip(m, 0.30, -0.08, 0.62)
        end = -0.68
        if kind == "silenced":
            m.part("can", DARK)
            _rod(m, 0.66, 1.42, 0.10, 0.10, around=20)
            end = -1.42
        return m, (0, 0.10, end), (0.09, 0.16, 0.02), 1.2 - end - 0.68
    if kind == "shotgun":
        m.part("barrel", STEEL)
        _rod(m, 0.2, 2.5, 0.075, 0.14)
        _rod(m, 0.2, 2.25, 0.07, -0.04)
        m.part("body", DARK).box((0.19, 0.38, 0.85), (0, 0.04, 0.10)).box((0.04, 0.02, 0.36), (0, -0.32, 0.38)).box((0.04, 0.16, 0.02), (0, -0.24, 0.20))
        m.part("wood", WOOD).box((0.20, 0.20, 0.75), (0, -0.05, -1.05))
        with m.place((0, -0.05, 0.5), (12, 0, 0)):
            m.box((0.15, 0.30, 1.35), (0, -0.06, 0.62))
        return m, (0, 0.14, -2.5), (0.11, 0.10, 0.05), 4.4
    if kind == "minigun":
        m.part("barrels", STEEL)
        for i in range(6):
            import math
            _rod(m, 0.4, 3.0, 0.055, 0.17 * math.sin(i * math.pi / 3), 0.17 * math.cos(i * math.pi / 3), 10)
        for q in (0.8, 1.8, 2.8):
            _rod(m, q, q + 0.08, 0.26, around=24)
        m.part("body", DARK)
        _rod(m, -0.9, 0.42, 0.30, around=24)
        m.box((0.5, 0.36, 0.7), (0, -0.30, 0.3)).box((0.08, 0.08, 0.9), (0, 0.45, 0.2)).box((0.08, 0.3, 0.08), (0, 0.32, -0.15)).box((0.08, 0.3, 0.08), (0, 0.32, 0.55))
        return m, (0, 0.17, -3.0), (0.32, 0.0, 0.2), 4.2
    long = kind == "sniper"
    tip = 3.4 if long else 1.95
    m.part("barrel", STEEL)
    _rod(m, 0.3, tip, 0.05 if long else 0.042, 0.08)
    if long:
        m.box((0.24, 0.13, 0.30), (0, 0.08, -tip + 0.10))
        _rod(m, -0.55, 0.45, 0.085, 0.42, around=20)  # the scope
        _rod(m, 0.40, 0.62, 0.12, 0.42, around=20)
        m.box((0.05, 0.14, 0.08), (0, 0.30, -0.28)).box((0.05, 0.14, 0.08), (0, 0.30, 0.28))
    else:
        _rod(m, tip - 0.22, tip, 0.062, 0.08)
        m.box((0.04, 0.26, 0.05), (0, 0.22, -1.45)).box((0.05, 0.16, 0.05), (0, 0.26, 0.36))
    m.part("body", DARK).box((0.17, 0.30, 1.25), (0, 0.06, 0.05)).box((0.10, 0.05, 1.1), (0, 0.23, 0.0)).box((0.04, 0.02, 0.34), (0, -0.30, 0.36)).box((0.04, 0.17, 0.02), (0, -0.21, 0.19))
    m.part("guard", GRIP).box((0.19, 0.22, 1.0 if not long else 1.3), (0, 0.06, -1.02 if not long else -1.2))
    for i in range(7):
        m.box((0.20, 0.03, 0.06), (0, 0.17, -0.66 - i * 0.13))
    with m.place((0, -0.08, -0.16), (10, 0, 0)):
        m.box((0.10, 0.72 if not long else 0.5, 0.30), (0, -0.30, 0))
    _grip(m, 0.50, -0.08, 0.50, 0.20, 0.13, 20)
    _rod(m, -1.35, -0.6, 0.07, 0.08)
    m.box((0.14, 0.44, 0.62), (0, -0.05, 1.35))
    return m, (0, 0.08, -tip - (0.05 if long else 0)), (0.10, 0.12, -0.02), tip + 1.66


def vault_door(size: float) -> tuple[Model, Model]:
    """(the leaf, the frame) of a round bank vault door as high as `size`, its front toward +Z, its foot at y = 0."""
    import math
    r, y = size * 0.40, size * 0.5
    f = Model(4)
    f.part("frame", "#6C7076")
    with f.place((0, y, 0), (90, 0, 0)):
        f.revolve([(r * 1.02, -0.5), (r * 1.24, -0.5), (r * 1.24, 0.35), (r * 1.14, 0.55), (r * 1.02, 0.55)], 64, False)
    m = Model(5)
    m.part("leaf", "#8B9096")
    with m.place((0, y, 0), (90, 0, 0)):
        m.revolve([(0, -0.55), (r * 0.92, -0.55), (r * 0.98, 0.1), (r, 0.1), (r, 0.75), (r * 0.94, 0.9), (r * 0.80, 0.9), (r * 0.78, 0.7), (r * 0.34, 0.7), (r * 0.32, 0.95), (0, 0.95)], 64, False)
    m.part("bolts", "#B9BEC4")
    for i in range(16):
        a = i * math.pi / 8
        with m.place((math.cos(a) * r * 0.87, y + math.sin(a) * r * 0.87, 1.0), (90, 0, 0)):
            m.revolve([(0, -0.12), (0.2, -0.12), (0.2, 0.08), (0.12, 0.14), (0, 0.14)], 6, False)
    for i in range(8):
        a = i * math.pi / 4 + 0.39
        with m.place((math.cos(a) * r * 0.56, y + math.sin(a) * r * 0.56, 0.82), (0, 0, math.degrees(a))):
            m.box((r * 0.42, 0.36, 0.24))
    m.part("wheel", "#C7A24A")
    ring = [(math.cos(q * math.pi / 12) * r * 0.26, y + math.sin(q * math.pi / 12) * r * 0.26, 1.7) for q in range(25)]
    m.tube(ring, 0.13, 10)
    for i in range(3):
        a = i * math.pi / 3
        m.tube([(-math.cos(a) * r * 0.26, y - math.sin(a) * r * 0.26, 1.7), (math.cos(a) * r * 0.26, y + math.sin(a) * r * 0.26, 1.7)], 0.09, 8)
    m.tube([(0, y, 0.9), (0, y, 1.75)], 0.26, 14)
    return m, f


def dynamite() -> Model:
    """Seven sticks in tape with a fuse, 2.4 studs high."""
    import math
    m = Model(6)
    m.part("sticks", "#A8281E")
    for i in range(7):
        a = i * math.pi / 3
        x, z = (0, 0) if i == 6 else (math.cos(a) * 0.33, math.sin(a) * 0.33)
        with m.place((x, 0, z)):
            m.revolve([(0, -1.0), (0.15, -1.0), (0.16, -0.96), (0.16, 0.96), (0.15, 1.0), (0, 1.0)], 18, False)
    m.part("tape", "#1A1A1C")
    for y in (-0.5, 0.5):
        with m.place((0, y, 0)):
            m.revolve([(0.44, -0.13), (0.515, -0.13), (0.515, 0.13), (0.44, 0.13)], 6, False)
    m.part("fuse", "#C9B68C").tube([(0, 0.95, 0), (0.05, 1.2, 0.02), (0.2, 1.38, 0.05), (0.42, 1.42, 0.08)], 0.035, 8)
    return m


class StandIns:
    """Mixed into `flame.kit.Scene`."""

    def stand_in_gun(self, kind="rifle", where=(0, 4.5, 0), name="gun", parent=None) -> dict:
        """A gun TO JUDGE THE EFFECT ON when they gave no model: "pistol", "silenced", "smg", "rifle", "shotgun", "sniper", "minigun" (or "light", "medium", "heavy"). It does not ship; the game puts its own there. Same words as `s.gun(file)`: hand it to `s.gunfire`."""
        from .real import WORDS
        kind = WORDS.get(kind, kind)
        w = self._where(where)
        if name not in {b["id"] for b in self.bindings}:
            self.point(name, w.get("offset", (0, 0, 0)), kind="prop", parent=parent or w["binding"], label="The gun, its barrel toward -Z")
        m, muzzle, port, long = gun("rifle" if kind == "smg" else kind)
        self.prop(self.sculpt(f"stand-in-{kind}", m), color=None, binding=name, material="Metal")
        return {"binding": name, "muzzle": muzzle, "port": port, "length": long}

    def stand_in_vault_door(self, where=(0, 0, 0), size=13.0, name="vault-door") -> str:
        """A round bank vault door TO JUDGE THE EFFECT ON when they gave no model, its front toward +Z. For `s.door_blown(at, door)`."""
        self.point(name, where, kind="prop", label="The vault door, its front toward +Z")
        leaf, frame = vault_door(size)
        self.prop(self.sculpt("stand-in-vault-frame", frame), color=None, binding=name, material="Metal")
        self.prop(self.sculpt("stand-in-door-leaf", leaf), color=None, binding=name, material="Metal")
        self.__dict__.setdefault("_leaves", {})[name] = ((-size * 0.4, size * 0.1, -0.55), (size * 0.4, size * 0.9, 1.0))
        return name

    def stand_in_dynamite(self, where, name="dynamite", turn=(0, 0, 0)) -> tuple:
        """A bundle of dynamite TO JUDGE THE EFFECT ON when they gave no model. Gives back (its place, the end of its fuse) for `s.lit_charge(at, seconds, end)` and `s.door_blown(..., charge=place)`."""
        from .xform import euler_yxz
        self.point(name, where, kind="prop", label="The charge")
        self.prop(self.sculpt("stand-in-dynamite", dynamite()), color=None, binding=name, rotation=list(turn), material="SmoothPlastic")
        return name, (name, tuple(round(float(v), 3) for v in euler_yxz(turn) @ (0.42, 1.42, 0.08)))
