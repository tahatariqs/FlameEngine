"""What is thrown and launched in a realistic game: rockets, hand grenades, molotovs, smoke grenades, flashbangs."""
from __future__ import annotations

import math

import numpy as np

from .core import FlameError
from .rng import stream

G = 46.0  # studs a second squared, for things as big as a hand
THROWN = {"frag": (2.4, 11.0), "molotov": (0.0, 13.0), "smoke": (1.6, 16.0), "flash": (1.5, 9.0)}  # seconds until it goes off (0 = where it lands), how big


class Arsenal:
    """Mixed into `flame.kit.Scene`."""

    def _rocket_model(self) -> str:
        from .sculpt import Model
        m = Model(7)
        m.part("body", "#4A5038").revolve([(0, -1.15), (0.10, -1.05), (0.24, -0.62), (0.26, -0.30), (0.13, 0.02), (0.13, 0.85), (0.17, 0.95), (0.10, 1.02), (0, 1.02)], around=16, smooth=True)
        m.part("fins", "#2C2F2B")
        for i in range(4):
            a = math.pi / 2 * i + math.pi / 4
            m.feather((math.cos(a) * 0.1, 0.55, math.sin(a) * 0.1), (math.cos(a) * 0.55, 0.65, math.sin(a) * 0.55), (-math.sin(a), 0, math.cos(a)), 0.75, 0.30)
        return self.sculpt("rocket", m)

    def rocket(self, at, frm, to, size=20.0, speed=150.0, kind="fuel", thing=None, floor=0.0, backblast=True, power=1.0, debris=None) -> dict:
        """A ROCKET IS FIRED, FLIES AND HITS (an RPG, a missile): the flash and the cloud that blow out behind whoever fires it, the dust off the road, the motor that lights a moment later, a tail of flame with a light in it, a line of smoke that hangs in the air and curls, and the explosion where it lands.
        `frm` = the mouth of the launcher, `to` = where it hits. `speed` in studs a second: a real one is too fast to see, 110 to 170 reads well. `kind`, `size`, `power` and `debris` as in `s.real_explosion`; `kind=None` when something else happens there: `s.car_explodes(r["hit"], car)`. `thing` = the place of their own rocket model (its nose toward -Z); without it Flame's own flies.
        Gives back {"hit": the moment it lands, "rocket": its place for the camera}."""
        t, a, b = self.time(at), np.array(self._spot(frm), float), np.array(self._spot(to), float)
        d = b - a
        far = float(np.linalg.norm(d))
        d /= max(far, 1e-6)
        T = far / float(speed) + 0.12
        side = np.cross(d, (0, 1, 0))
        side /= max(float(np.linalg.norm(side)), 1e-6)
        r = stream(self.seed + len(self.layers), "rocket")
        name = thing or self.point(self._name("rocket"), (0, 0, 0), kind="prop", label="The rocket, its nose toward -Z")
        if not thing:
            self.prop(self._rocket_model(), color=None, binding=name, rotation=[90, 0, 0], material="Metal")
        home = np.zeros(3) if not thing else np.array(self._spot(thing), float)
        yaw, pitch = math.degrees(math.atan2(-d[0], -d[2])), math.degrees(math.asin(float(np.clip(d[1], -1, 1))))
        wob = float(r.uniform(0.12, 0.22)) * min(1.0, far / 60)
        way, turn = [], []
        for i in range(25):
            u = i / 24
            q = u * T
            s = min(1.0, (q / T) ** 1.18)  # slow out of the tube, then the motor pushes
            w = math.sin(math.pi * u)
            p = a + d * far * s + side * math.sin(u * 13) * wob * w + np.array([0, 1.0, 0]) * (math.cos(u * 10) * wob * w - 0.012 * far * w)
            if thing and float(np.linalg.norm(home - a)) < 12:  # it lies in the tube and slides out of it
                p = p + (home - a) * max(0.0, 1 - 5 * u)
            way.append((round(q, 4), tuple(round(float(v), 3) for v in p - home), "linear"))
            turn.append((round(q, 4), (round(pitch, 2), round(yaw, 2), round(300 * u, 1)), "linear"))
        if not thing:  # it is not there before it is fired
            way = [(0, way[0][1], "linear"), *way[1:]]
        self.move(name, t, way, turn=turn)
        self.gone(t + T, name)
        # out of the back of the tube
        back = tuple(float(v) for v in -d)
        if backblast:
            tail = tuple(float(v) for v in a - d * 2.6)
            place = self.point(self._name("tube"), tail)
            self._jet(t, (place, (0.0, 0.0, 0.0)), self.flipbook("gun-gas", 1024, 2, 0.1, "ember", seed=6, kind=3.0, prongs=0.0), 0, 11.0, back, r)
            self.add("card", t, 0.17, tuple(float(v) for v in a - d * 5.2), "backblast", asset=self.fire_sheet("jet", 3, 0.45), axial=True, rotation=[round(-pitch, 2), round(yaw - 90, 2), 0], size=[[0, [3.0, 2.4]], [0.04, [8.6, 4.4], "expo-out"], [0.17, [10.5, 5.4]]], opacity=[[0, 1], [0.08, 0.9], [0.17, 0]], brightness=3.0, blend="additive", play=[[0, 0.1, "linear"], [0.17, 0.6]], importance=9)
            self._jet(t, (self.point(self._name("mouth"), tuple(float(v) for v in a)), (0.0, 0.0, 0.0)), self.flipbook("gun-gas", 512, 2, 0.1, "ember", seed=8, kind=0.0, prongs=0.0), 1, 3.2, tuple(float(v) for v in d), r)
            self.light(t, 0.10, tuple(float(v) for v in a - d * 4 + (0, 0.5, 0)), 3, 34, "#FFB068", [[0, 9.0], [0.05, 5.0], [0.10, 0]])
            for k, (much, op, n) in enumerate(((9.0, 0.10, 150), (4.4, 0.08, 70))):
                i = self.smoke(t + 0.01, 0.06, tail if k == 0 else tuple(float(v) for v in a), "gun", much, color="#BDB8B0", opacity=op, soaks=0.4, count=n, way=back if k == 0 else tuple(float(v) for v in d), wind=(0.6, 0.2, 0.2))
                next(q for q in self.layers if q["id"] == i)["lifeSeconds"] = 3.4 if k == 0 else 1.8
            if floor is not None and a[1] - floor < 9:
                self.smoke(t + 0.03, 2.4, (tail[0], floor + 0.1, tail[2]), "ring", 15, color="#A59A8A", opacity=0.10, count=80, floor=floor, soaks=0.4)
            self.shake(t, 0.45, 0.25)
        # the motor
        lit, burns = t + 0.05, T - 0.05
        self.add("card", lit, burns, (name, (0, 0, 2.7)), "rocket-flame", asset=self.fire_sheet("jet", 3, 0.45), axial=True, rotation=[0, -90, 0], size=[[0, [1.5, 0.8]], [0.12, [4.6, 1.7]], [burns, [5.0, 1.8]]], brightness=2.6, blend="additive", play=[[0, 0, "linear"], [burns, round(burns / 0.45, 3)]], zOffset=0.1, importance=9)
        self.glow(lit, burns, (name, (0, 0, 1.3)), 2.6, "#FFD9A0", 2.6, 0.95)
        self.light(lit, burns, (name, (0, 0, 2.0)), 3, 26, "#FFA654", [[0, 2.0], [0.1, 3.4], [burns, 3.4]])
        i = self.smoke(lit, burns, (name, (0, 0, 2.2)), "streak", 2.6, color="#CFCBC4", shade="#6E6A66", opacity=0.34, count=320, wind=(0.7, 0.35, 0.25))
        l = next(q for q in self.layers if q["id"] == i)
        l |= {"lifeSeconds": 3.2, "spread": 0.10, "scatter": 0.25, "launch": [0, 0, 6], "swirl": 0.55}
        self.add("stream", lit, burns, (name, (0, 0, 1.6)), "rocket-sparks", asset=self.streak_art, rate=130, lifetimeSeconds=[0.10, 0.45], speed=[18, 60], spreadDegrees=[16, 16], rotation=[90, 0, 0], acceleration=[0, -20, 0], drag=2, size=[[0, 0.09], [1, 0.02]], squash=2.0, orientation="VelocityParallel", color=[[0, "#FFF0C8"], [0.5, "#FFB04A"], [1, "#D8480F"]],
                 brightness=3.2, lightEmission=1, lightInfluence=0, space="world", importance=5)
        hit = t + T
        if kind and hit < self.seconds - 0.1:
            self.real_explosion(hit, tuple(float(v) for v in b - d * 0.4), size, kind, power, floor=floor, debris=debris)
        return {"hit": round(hit, 4), "rocket": name}

    def shooter(self, gun, kind="rifle", floor=0.0, name=None, **look) -> str | None:
        """SOMEBODY HOLDS THE GUN: a person stands behind it, the right hand at its grip, the left one at its front, the head over the sights, and arms and chest take every kick. `s.gunfire` does it by itself for a gun out of `s.gun(...)`; call it before for another look: `outfit="suit"`, or `shirt="jacket"`, `pants="cargo"` by name (`flame kit look_of` lists them) with `color="#2E343B"` as their colour.
        For the film only: in the game your own player holds it. Gives back the name of the person."""
        from . import motion
        from .xform import euler_yxz
        host = gun["binding"]
        done = self.__dict__.setdefault("_shooters", {})
        if host in done:
            return done[host]["name"]
        short = kind in ("pistol", "silenced", "smg")
        g = np.array(self._place_at(host, 0.0), float)
        hold = gun.get("hold") or {}
        long, tip = gun.get("length", 4.0), np.array(gun["muzzle"], float)
        back = tip[2] + long
        grip = np.array(hold.get("grip") or ((0, tip[1] - 0.16 * long, back - 0.16 * long) if short else (0, tip[1] - 0.10 * long, tip[2] + 0.69 * long)), float)
        yaw = -8.0 if short else -34.0
        turn = euler_yxz((0, yaw, 0))
        arm, sh = 1.52, np.array([1.0, 0.763, 0.0])
        want = np.array([0.10, 1.14, -1.32]) if short else np.array([0.34, 1.02, -1.18])  # where the right hand is, from the middle of the body, before it turns
        root = g + grip - want
        if floor is not None and abs(root[1] - floor - motion.STAND) < 0.75:
            root[1] = floor + motion.STAND - 0.10  # he stands on the ground and lifts his arms to it
        left0 = turn @ (sh * (-1, 1, 1)) + root
        if short:
            fore = grip + (-0.16, -0.10, -0.10)
        else:  # as far to the front as the left arm reaches
            low = np.array(hold.get("fore") or (0, grip[1] + 0.02 * long, 0), float)
            reach = [np.array([low[0] - 0.05, low[1], z]) for z in np.linspace(tip[2] + 0.30 * long, grip[2] - 0.30, 24)]
            fore = next((p for p in reach if np.linalg.norm(g + p - left0) < arm), reach[-1])
        name = name or f"shooter-{host}"
        if not look.get("outfit"):  # dark jacket, cargo trousers, gloves: nobody in particular
            look = {"shirt": "jacket", "pants": "cargo", "face": "plain", "color": "#2E343B", "accent": "#59636E", "head": "#E3B895", "gloves": "#17181A", "feet": "#1B1A1A", "mood": "focus", "wears": [dict(mesh="hair", style="short", color="#1E1713")], **look}
        if str(look.get("shirt", "")).startswith("#"):  # somebody gave the colour of the shirt
            look = {**look, "color": look["shirt"], "shirt": "jacket"}
        self.victim(name, tuple(float(v) for v in root), pose="ready", floats=0, turn=(0, yaw, 0), **look)
        a = self._stand_in(name)
        a["idle"] = {}
        done[host] = {"name": name, "grip": grip, "fore": fore, "root": root, "yaw": yaw, "g": g, "short": short}
        a["pose"] = self._aims(done[host], np.zeros(3), (0, 0, 0), 0.0)
        return name

    def _aims(self, h, at, turn, push) -> dict:
        """The pose of somebody whose gun has moved by `at` and turned by `turn`; `push` = how far the kick throws the chest back, in degrees."""
        from . import motion
        from .xform import CF, euler_of, euler_yxz
        R, root = euler_yxz(turn), CF(tuple(h["root"]), euler_yxz((0, h["yaw"], 0)))
        P = {"Waist": (-5 + push, 0, 0), "Neck": (1 - 0.7 * push, -0.92 * h["yaw"], 0 if h["short"] else 7), "LeftHip": (26, 4, -8), "LeftKnee": (-22, 0, 0), "RightHip": (-20, -8, 10), "RightKnee": (-12, 0, 0), "LeftAnkle": (-4, 0, 6), "RightAnkle": (30, 0, -8)}
        pose = {j: CF((0, 0, 0), euler_yxz(r)) for j, r in P.items()}
        for chain, spot, pole in (("right-hand", h["grip"], (0.75, -0.8, 0.3)), ("left-hand", h["fore"], (-0.75, -0.8, 0.2))):
            goal = h["g"] + at + R @ spot
            pose = motion.solve_limb(pose, chain, CF(tuple(goal)), 1.0, root=root, pole=pole)
        out = {}
        for j, cf in pose.items():
            e, was = np.array(euler_of(cf.r)), np.array(h.get("last", {}).get(j, (0, 0, 0)), float)
            e = was + (e - was + 180) % 360 - 180  # never the long way round
            out[j] = [round(float(v), 2) for v in e]
        h["last"] = out
        return out

    def _braced(self, gun, when, rest) -> None:
        """Arms and chest go along with the gun at every shot."""
        h = getattr(self, "_shooters", {}).get(gun["binding"])
        l = next((q for q in self.layers if q["kind"] == "path" and q["binding"] == gun["binding"]), None)
        if not h or not l:
            return
        from .curves import compile_curve, sample
        t0 = self.time(l["startMarker"]) + l.get("offsetSeconds", 0)
        track = lambda ks: compile_curve([{"t": k[0], "v": k[1], "ease": k[2] if len(k) > 2 else "smooth"} for k in ks], 3)
        way, spin = track(l["keys"]), track(l["turn"]) if l.get("turn") and isinstance(l["turn"][0], (list, tuple)) else None
        acts = []
        for i, t in enumerate(when):
            after = when[i + 1] if i + 1 < len(when) else t + 9
            for d, push in ((0, 0.0), (0.033, 0.5), (0.067, 1.0), (0.14, 0.7), (rest, 0.15), (rest + 0.12, 0)):
                if t + d >= after - 0.004:
                    break
                q = max(0.0, t + d - t0)
                at, turn = np.array(sample(way, q)), sample(spin, q) if spin else (0, 0, 0)
                acts.append((t + d, self._aims(h, at, turn, push * (4.6 if h["short"] else 8.0) * min(1.6, 0.5 + rest)), "linear"))
        a = self._stand_in(h["name"])
        old = a.get("acts", [])
        a["acts"] = sorted([*old, *[[round(t, 3), p, e] for t, p, e in acts]], key=lambda q: q[0])

    def _lob(self, frm, to, floor, thin) -> tuple[list, float, float]:
        """An arc, then two or three small jumps and a roll: ([(second, place)], when it first touches, when it lies)."""
        a, b = np.array(frm, float), np.array(to, float)
        far = math.hypot(b[0] - a[0], b[2] - a[2])
        T = min(1.6, 0.45 + far / 58)
        low = floor + thin if floor is not None else float(b[1])
        v = np.array([(b[0] - a[0]) / T, (low - a[1]) / T + G * T / 2, (b[2] - a[2]) / T])
        way, t, p, last = [], 0.0, a.copy(), 1.0
        for up, on, flat in ((None, 1.0, False), (0.26, 0.34, False), (0.10, 0.20, False), (0.0, 0.12, True)):
            if up is not None:
                fall = abs(v[1])
                v = np.array([v[0] * on / last, fall * up, v[2] * on / last])
            last = on
            D = T if up is None else max(0.10, 2 * v[1] / G) if not flat else 0.55
            for i in range(9 if up is None else 5):
                q = D * i / (8 if up is None else 4)
                ease = q if not flat else D * (1 - (1 - q / D) ** 2) / 2
                way.append((round(t + q, 4), (p[0] + v[0] * ease, low if flat else max(low if up is not None else -1e9, p[1] + v[1] * q - G * q * q / 2), p[2] + v[2] * ease)))
            p = np.array(way[-1][1])
            t += D
            v[1] = v[1] - G * D if not flat else 0
        clean = [way[0]]
        for w in way[1:]:
            if w[0] > clean[-1][0] + 1e-3:
                clean.append(w)
        return clean, T, t

    def grenade(self, at, frm, to, kind="frag", thing=None, fuse=None, size=None, color=None, floor=0.0, seconds=None, rag=None, blind=1.0) -> dict:
        """SOMETHING IS THROWN AND GOES OFF, the throw included: it tumbles in an arc from the hand, jumps on the ground, rolls, lies, and
          "frag"     a hand grenade: one hard white flash, thrown dirt and dust, sharp pieces, a burnt spot
          "molotov"  a bottle with a burning rag: it bursts where it lands, burning petrol splashes out and runs over the ground, a carpet of flames that dies out from the edge
          "smoke"    it hisses, then a thick cloud that rolls out over the ground, hides whoever stands in it and drifts away; `color` for a signal smoke
          "flash"    a flashbang: the picture is burnt out white, comes back slowly, sparks and a thin ring of smoke. `blind` = how much the picture suffers (0 for whoever only looks on)
        `thing` = the place of their model (`s.model("models/grenade.glb", (0, -50, 0), length=0.9)`), else Flame's own; `fuse` = seconds from the throw until it goes off, `size` = how wide in studs, `seconds` = how long smoke or fire lasts. Gives back {"lands", "goes", "at": the place, "thing"}."""
        if kind not in THROWN:
            raise FlameError(f"There is no grenade '{kind}'.", "unknown-kind", fix="Use one of " + ", ".join(THROWN))
        from .kit import mix
        t = self.time(at)
        wait, S = THROWN[kind]
        S = float(size or S)
        way, touch, lies = self._lob(self._spot(frm), self._spot(to), floor, 0.22)
        goes = touch if kind == "molotov" else max(touch + 0.05, float(fuse if fuse is not None else max(wait, lies + 0.25)))
        way = [w for w in way if w[0] < goes] + [(round(goes, 4), tuple(np.array([np.interp(goes, [w[0] for w in way], [w[1][i] for w in way]) for i in range(3)])))]
        name = thing or self.point(self._name("thrown"), (0, 0, 0), kind="prop", label="What is thrown")
        if not thing:
            self.prop(self._can(kind), color=None, binding=name, material="Glass" if kind == "molotov" else "Metal")
        home = np.array(self._spot(name), float)
        r = stream(self.seed + len(self.layers), "grenade")
        spin = [float(r.uniform(360, 620)), float(r.uniform(-90, 90)), 0.0]
        turn = lambda q: tuple(round(v * min(q, touch) / touch + (90.0 - v % 90 if i == 0 else 0) * min(1.0, max(0.0, q - touch) / 0.3) + (240 * max(0.0, min(q, lies) - touch) if i == 1 else 0), 1) for i, v in enumerate(spin))
        self.move(name, t, [(q, tuple(round(float(v), 3) for v in np.array(p) - home), "linear") for q, p in way], turn=[(q, turn(q), "linear") for q, _ in way])
        spot = tuple(round(float(v), 3) for v in way[-1][1])
        low, g = (floor if floor is not None else spot[1]), t + goes
        end = self.seconds - g - 0.05
        if touch < goes and kind != "molotov":
            self.smoke(t + touch, 0.05, (way[8][1][0], low + 0.05, way[8][1][2]), "gun", 1.2, color="#A79C8E", opacity=0.10, count=14)
        if kind == "molotov":
            self.burning(max(0, t - 0.02), touch + 0.02, (name, rag or (0, 0.75, 0)), 0.75, smoke=0.0, light=0.35, ends=False)
        if end < 0.1:
            return {"lands": round(t + touch, 4), "goes": round(g, 4), "at": spot, "thing": name}
        if kind != "smoke":
            self.gone(g, name)
        if kind == "frag":
            self.real_explosion(g, (spot[0], low + 0.4, spot[2]), S, "grenade", 1.0, floor=floor, fires=0)
        elif kind == "molotov":
            self._petrol(g, (spot[0], low, spot[2]), S, float(seconds or 6.0), r)
        elif kind == "flash":
            p = (spot[0], low + 0.3, spot[2])
            self.glow(g, 0.09, p, S * 2.2, "#FFFFFF", 4.0, 1.0)
            self.light(g, 0.16, p, 6, 60, "#F4F6FF", [[0, 26], [0.05, 14], [0.16, 0]])
            self.hot_sparks(g, p, 90, (30, 95), (0.12, 0.5), 0.09, ["#FFFFFF", "#FFE9B0", "#FFB04A"], 30, None, (180, 180), 1.8, 4.0)
            self.smoke(g + 0.01, 0.05, p, "gun", S * 0.9, color="#E2E2E2", opacity=0.16, count=130, way=(0, 1, 0))
            self.smoke(g + 0.05, 0.5, p, "plume", S * 0.5, color="#D8D6D2", opacity=0.30, count=60, soaks=0.4)
            self.smoke(g + 0.02, 1.8, (p[0], low, p[2]), "ring", S * 2.2, color="#B8B2A8", opacity=0.10, count=60, floor=low)
            self.shake(g, 1.0, 0.4)
            if blind > 0:
                T, k = min(end, 2.6), float(min(1.0, blind))
                self.add("post", g, T, None, "blinded", brightness=[[0, 0], [0.02, round(0.98 * k, 3)], [round(T * 0.22, 3), round(0.90 * k, 3)], [round(T * 0.6, 3), round(0.28 * k, 3), "ease-out"], [T, 0]], saturation=[[0, 0], [0.02, round(-0.8 * k, 3)], [T * 0.6, round(-0.5 * k, 3)], [T, 0]], contrast=[[0, 0], [0.02, round(-0.3 * k, 3)], [T, 0]], flash=True, importance=9)
        else:
            T, c = min(end, float(seconds or 9.0)), color or "#D9DADC"
            shade = mix(c, "#1C2030", 0.55)
            can = (name, (0, 0.35, 0)) if thing else (spot[0], low + 0.45, spot[2])
            i = self.smoke(g, min(1.2, T), can, "plume", S * 0.22, color=c, shade=shade, opacity=0.55, count=110, soaks=0.5)  # it spits first
            next(q for q in self.layers if q["id"] == i).update(launch=[2.0, 15.0, 1.0], scatter=0.16, lifeSeconds=1.6, drag=3.0)
            for much, late, op, n, up in ((1.0, 0.25, 0.80, 230, 1.6), (0.72, 0.9, 0.70, 130, 3.0)):
                i = self.smoke(g + late, max(0.3, T - late), can, "dust", S * much, color=c, shade=shade, opacity=op, count=n, wind=(0.9, 0, 0.35), rise=up, soaks=0.5)
                l = next(q for q in self.layers if q["id"] == i)
                l.update(launch=[0, 5.0, 0], scatter=1.7, lifeSeconds=5.5, drag=1.1, spread=round(S * 0.05, 2), pieceSize=[round(S * 0.07, 2), round(S * 0.62 * much, 2)], swirl=round(S * 0.10, 2))
        return {"lands": round(t + touch, 4), "goes": round(g, 4), "at": spot, "thing": name}

    def _can(self, kind) -> str:
        from .sculpt import Model
        m = Model(5)
        if kind == "molotov":
            m.part("glass", "#5E7A3C").revolve([(0, -0.55), (0.24, -0.55), (0.26, -0.48), (0.26, 0.05), (0.20, 0.22), (0.09, 0.36), (0.08, 0.60), (0, 0.60)], around=16, smooth=True)
            m.part("rag", "#D9CDB4").feather((0, 0.52, 0), (0.35, 0.9, 0.1), (0, 0, 1), 0.5, 0.26)
        elif kind == "frag":
            m.part("body", "#4C5236").revolve([(0, -0.34), (0.16, -0.32), (0.26, -0.18), (0.29, 0.0), (0.26, 0.18), (0.14, 0.30), (0, 0.32)], around=14, smooth=True)
            m.part("top", "#8A8C8E").revolve([(0, 0.28), (0.10, 0.28), (0.10, 0.46), (0, 0.46)], around=10, smooth=False).feather((0.08, 0.44, 0), (0.55, -0.9, 0), (0, 0, 1), 0.6, 0.12)
        else:
            m.part("body", "#5A6058" if kind == "smoke" else "#2E3234").revolve([(0, -0.40), (0.19, -0.40), (0.20, -0.36), (0.20, 0.30), (0.17, 0.36), (0, 0.36)], around=16, smooth=False)
            m.part("band", "#C8C6BE" if kind == "smoke" else "#8E959A").revolve([(0.202, 0.02), (0.212, 0.02), (0.212, 0.14), (0.202, 0.14)], around=16, smooth=False)
            m.part("top", "#8A8C8E").revolve([(0, 0.34), (0.08, 0.34), (0.08, 0.50), (0, 0.50)], around=10, smooth=False).feather((0.07, 0.48, 0), (0.35, -0.95, 0), (0, 0, 1), 0.62, 0.11)
        return self.sculpt(f"thrown-{kind}", m)

    def _petrol(self, g, where, S, seconds, r) -> None:
        """A bottle of burning petrol bursts on the ground."""
        x, low, z = where
        end = self.seconds - g - 0.05
        T = min(end, seconds)
        self.debris(g, (x, low + 0.3, z), 26, (0.06, 0.26), (6, 24), 0.55, 70, (1.6, 2.6), low, 0.2, colors=["#6E8A4C", "#A8BC88"], kind="plate", material="Glass", spread=80)
        self.real_explosion(g, (x, low + S * 0.12, z), S * 0.62, "fuel", 0.8, floor=low, smoke=0.0, scorch=False, fires=0, shards=False, seconds=1.1)
        self.hot_sparks(g, (x, low + 0.4, z), 46, (8, 30), (0.25, 0.9), 0.16, ["#FFF0C0", "#FF9A30", "#E8500C"], 50, (0, 1, 0), (75, 75), 1.0, 1.6)  # drops of it fly on
        n = 19
        for i in range(n):  # it runs out over the ground, and the edge goes out first
            u = math.sqrt((i + 0.4) / n)
            a = 2.39996 * i + float(r.uniform(-0.3, 0.3))
            d, late = S * 0.46 * u, 0.04 + 0.34 * u
            wide = S * (0.46 - 0.20 * u) * float(r.uniform(0.8, 1.15))
            stay = min(end - late - 0.05, T * (1.0 - 0.42 * u) * float(r.uniform(0.85, 1.0)))
            if stay > 0.3:
                self.burning(g + late, stay, (x + math.cos(a) * d, low, z + math.sin(a) * d * 0.9), wide, smoke=0.55 if i in (0, 3) else 0.0, light=1.6 if i == 0 else 0.0, spread=0.5, high=float(r.uniform(0.62, 1.0)) * (1.05 - 0.4 * u), seed=i)
        stay = end - 0.1
        self.add("card", g + 0.05, stay, (x, low + 0.05, z), "petrol-burnt", asset=self.paint("scorch", 1024, ["#000000", "#5A1604", "#FF6A1C", "#FFC062"], seed=5, glow=0.35), size=[[0, [S * 0.4] * 2, "expo-out"], [0.45, [S * 1.15] * 2], [stay, [S * 1.15] * 2]], opacity=[[0, 0], [0.2, 0.9], [stay, 0.9]], blend="alpha", lit=0.8, rotation=[0, 40, 0], importance=4)
