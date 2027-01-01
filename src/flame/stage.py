"""Evaluate a compiled plan at a time and draw it. Evidence from here is always labelled `offline-schematic`."""
from __future__ import annotations

import json
import math

import numpy as np
from PIL import Image

from . import choreo, motion
from .atlas import frame_at
from .curves import sample, value
from .project import rgb
from .raster import Canvas, box_triangles
from .rng import stream
from .xform import CF, axis_angle, euler_yxz, look_at, unit

DEFAULT_VIEW = {"eye": [13, 9, 17], "target": [0, 3, 0], "fov": 50}
R15_SIZES = motion.SIZES


class Stage:
    """The preview's stand-in for a game: where bindings are, what the player looks like, which art to use."""

    def __init__(self, effect: dict, plan: dict, built: dict, art: bool = True, backdrop: str | None = None):
        self.plan, self.cfg, self.art, self.built = plan, effect.get("preview", {}), art, built
        self.backdrop = backdrop or self.cfg.get("stage", "dusk")
        self.tex: dict = {}
        self.meshes: dict = {}
        self.layers = {l["id"]: l for l in plan["layers"]}
        self.start_frames = {}
        self.particles = {l["id"]: self._particles(l) for l in plan["layers"] if l["kind"] in ("burst", "stream")}
        self.start_frames = {l["id"]: self.frame(l, l["start"]) for l in plan["layers"]}

    # -- bindings ------------------------------------------------------------------------------
    def binding(self, bid: str | None, t: float) -> CF:
        b = self.cfg.get("bindings", {}).get(bid, {})
        if "joint" in b:  # follows a posed rig part, e.g. a hand or a held blade
            P = self.character(t)[1]
            return P[b["joint"]] * CF(b.get("offset", (0, 0, 0)), euler_yxz(b.get("rotation", (0, 0, 0))))
        spec = next((x for x in self.plan.get("bindings", []) if x["id"] == bid), {})
        host = self.layers.get(spec.get("parent"))
        if host:
            t = choreo.own(host, t)
        if host and host["kind"] == "spine":  # a place on a creature: z <= 0 is in the head, z > 0 is that far down the body
            o = np.array(spec.get("offset", (0, 0, 0)), float)
            p, F = choreo.eval_spine(host, t, [max(0.0, o[2])])
            r = F[0] @ euler_yxz(sample(host["tracks"]["headTurn"], t)) if o[2] <= 0 else F[0]
            return self.placed(host, t) * CF(p[0], r) * CF((o[0], o[1], min(0.0, o[2])))
        if host and host["kind"] == "surface":  # a place on a cloth: offset is (U, V, height above it)
            u, v, h = spec.get("offset", (0.5, 0.5, 0))
            P = choreo.surface_parent(host, t, [u, min(1.0, u + 0.01) if u < 0.99 else u - 0.01], [v, v + 0.01 if v < 0.99 else v - 0.01])[0]
            x, z = unit((P[1, 0] - P[0, 0]) * (1 if u < 0.99 else -1)), (P[0, 1] - P[0, 0]) * (1 if v < 0.99 else -1)
            y = unit(np.cross(z, x))
            return self.placed(host, t) * CF(P[0, 0] + y * h, np.column_stack([x, y, np.cross(x, y)]))
        if "parent" in spec:  # carried by another binding, for example a blade's tip
            who = motion.JOINT.get(spec.get("part", ""))
            here = (self.character(t, spec["parent"])[1][who] if who else self.binding(spec["parent"], t) * CF((0, motion.STAND if spec.get("part") == "HumanoidRootPart" else 0, 0))) * CF(spec.get("offset", (0, 0, 0)), np.array(spec["rotation"]).reshape(3, 3) if "rotation" in spec else None)
            drive = next((l for l in self.plan["layers"] if l["kind"] == "path" and l["binding"] == bid), None)
            return here * path_pose(drive, max(choreo.own(drive, t), drive["start"])) if drive else here
        path = b.get("path")
        pos = np.array(b.get("position", (0, 0, 0)), float)
        rot = euler_yxz(b.get("rotation", (0, 0, 0)))
        if path:
            ts = [k[0] for k in path]
            pos = np.array([np.interp(t, ts, [k[1][i] for k in path]) for i in range(3)])
        pos = pos + np.array(b.get("velocity", (0, 0, 0)), float) * t
        drive = next((l for l in self.plan["layers"] if l["kind"] == "path" and l["binding"] == bid), None)
        if drive and t >= drive["start"]:
            q = path_pose(drive, choreo.own(drive, t))
            if drive.get("from"):
                return self.binding(drive["from"], t) * q
            pos, rot = pos + q.p, rot @ q.r
        return CF(pos, rot)

    def frame(self, l: dict, t: float) -> CF:
        base = self.binding(l.get("binding") or self.plan.get("anchor"), choreo.wall(l, t))
        return base * CF(l["offset"], np.array(l["rotation"]).reshape(3, 3))

    def placed(self, l: dict, t: float) -> CF:
        return self.start_frames[l["id"]] if l["space"] == "world" else self.frame(l, t)

    def character(self, t: float, who: str | None = None):
        """(joints, parts) of the character of the preview, or of another binding that is one."""
        pose = {}
        for l in self.plan["layers"]:
            if l["kind"] == "pose" and l["start"] <= t and who in (None, l["binding"]):
                te = choreo.own(l, t)
                ct = min((te - l["start"]) * l["rate"], l["clip"]["duration"])
                w = value(l["tracks"]["weight"], te) if te < l["finish"] else 0
                src = motion.solve_clip(l["clip"], ct)
                for j, cf in src.items():
                    if not l.get("mask") or j in l["mask"]:
                        b = pose.get(j, CF())
                        pose[j] = CF(b.p + (cf.p - b.p) * w, motion.slerp_matrix(b.r, cf.r, w))
        at = {"binding": who} if who else self.cfg.get("character", {})
        root = self.binding(at["binding"], t) if "binding" in at else CF(at.get("position", (0, 0, 0)), euler_yxz(at.get("rotation", (0, 0, 0))))
        if not any(l["kind"] == "path" and l.get("from") and l["binding"] == at.get("binding") for l in self.plan["layers"]):
            root = CF(root.p + np.array([0, motion.STAND, 0]), root.r)
        for l in self.plan["layers"]:
            if l["kind"] == "reach" and l["start"] <= t < l["finish"] and who in (None, l["binding"]):
                tgt = self.binding(l["to"], choreo.wall(l, t)).p if l.get("to") else root.at(l["toOffset"])
                pose = motion.solve_limb(pose, l["chain"], CF(tgt), value(l["tracks"]["weight"], t), root=root, pole=l.get("pole"))
        return motion.forward(pose, root=root)

    def figure(self, bid: str, t: float) -> dict:
        """{joint: (where the part is, its size)} of whoever stands behind a binding: a character of the plan, or an actor of the preview."""
        who = self.cfg.get("character", {})
        other = next((a for a in self.cfg.get("actors", []) if a.get("binding") == bid and not a.get("main")), None)
        if bid not in ("caster", who.get("binding")) and any(l["kind"] == "pose" and l["binding"] == bid for l in self.plan["layers"]):
            P, k = self.character(t, bid)[1], 1.0
        elif other and bid != who.get("binding"):
            pose = {j: CF((0, 0, 0), euler_yxz(r)) for j, r in other.get("pose", {}).items()}
            for j, (r, amp, hz, ph) in other.get("idle", {}).items():
                pose[j] = pose.get(j, CF()) * CF((0, 0, 0), euler_yxz(np.array(r) * amp * math.sin(2 * math.pi * hz * t + ph)))
            root, k = self.binding(bid, t) * CF(other.get("offset", (0, 0, 0)), euler_yxz(other.get("rotation", (0, 0, 0)))), other.get("scale", 1.0)
            P = {j: CF(root.at((p.p + (0, 3 if other.get("standing", True) else 0, 0)) * k), root.r @ p.r) for j, p in motion.forward(pose)[1].items()}
        else:
            P, k = self.character(t)[1], who.get("scale", 1.0)
        return {j: (cf, np.array(R15_SIZES[j]) * k) for j, cf in P.items() if j in R15_SIZES}

    # -- art ------------------------------------------------------------------------------------
    def texture(self, aid, role="image"):
        b = self.built.get(aid) if aid else None
        if not self.art or not b or b["status"] != "ready" or role not in b["files"]:
            return None
        k = (aid, role)
        if k not in self.tex:
            self.tex[k] = np.asarray(Image.open(b["files"][role]).convert("RGBA")).astype(np.float32) / 255
        return self.tex[k]

    def mesh(self, aid):
        b = self.built.get(aid) if aid else None
        if not self.art or not b or b["status"] != "ready" or not {"mesh", "fracture"} & set(b["files"]):  # a picture, a liquid, a model of the buyer's: nothing this simple view can draw
            return None
        if aid not in self.meshes:
            self.meshes[aid] = json.loads((b["files"].get("mesh") or b["files"]["fracture"]).read_text())
        return self.meshes[aid]

    def liquid(self, aid):
        b = self.built.get(aid) if aid else None
        if not self.art or not b or b["status"] != "ready":
            return None
        if aid not in self.meshes:
            from . import liquid
            self.meshes[aid] = liquid.load(b["files"]["liquid"])
        return self.meshes[aid]

    # -- particles --------------------------------------------------------------------------------
    def _particles(self, l):
        """A model of engine particles. Roblox picks its own random values, so only the statistics should match."""
        rng = stream(self.plan["seed"], l["id"], "preview")
        if l["kind"] == "burst":
            births = [l["start"]] * l["count"]
        else:
            births, acc, t, dt = [], 0.0, l["start"], 1 / 120
            while t < l["stop"]:
                acc += value(l["tracks"]["rate"], t) * dt
                while acc >= 1:
                    births.append(t + rng.random() * dt)
                    acc -= 1
                t += dt
        out = []
        for b in births:
            lx, ly = l["spread"]
            ax, ay = math.radians(rng.uniform(-lx, lx)), math.radians(rng.uniform(-ly, ly))
            d = axis_angle((1, 0, 0), ax) @ axis_angle((0, 0, 1), ay) @ np.array([0, 1.0, 0])
            o, em = np.zeros(3), l.get("emitter")
            if em:
                s = np.array(em["size"]) / 2
                if em["shape"] == "Box":
                    o = rng.uniform(-1, 1, 3) * s
                else:
                    a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.0, 1)) if not em["surface"] else 1.0
                    if em["shape"] == "Sphere":
                        n = unit(rng.normal(size=3))
                        o = n * s * (1 if em["surface"] else rng.random() ** (1 / 3))
                        d = -n if em["inward"] else n
                    else:
                        r = max(r, 1 - em["partial"]) if em["shape"] == "Disc" else r
                        o = np.array([math.cos(a) * s[0] * r, rng.uniform(-1, 1) * s[1] * (em["shape"] == "Cylinder"), math.sin(a) * s[2] * r])
                        if em["shape"] == "Cylinder":
                            d = unit([math.cos(a), 0, math.sin(a)]) * (-1 if em["inward"] else 1)
            out.append((b, rng.uniform(*l["lifetime"]), o, d * rng.uniform(*l["speed"]), rng.uniform(*l["rotationRange"]), rng.uniform(*l["rotationSpeed"])))
        return out

    # -- drawing ---------------------------------------------------------------------------------
    def camera(self, t: float, view) -> tuple[CF, float]:
        v = {**DEFAULT_VIEW, **self.cfg.get("views", {}).get("player", {})} if view in ("player", "cinematic") else {**DEFAULT_VIEW, **self.cfg.get("views", {}).get(view, view if isinstance(view, dict) else {})}
        cam, fov = look_at(v["eye"], v["target"]), v["fov"]
        if view == "cinematic":
            for l in self.plan["layers"]:
                if l["kind"] == "camera" and l["start"] <= t < l["finish"]:
                    cam, fov = directed_camera(l, t, self.placed(l, t) if l["space"] == "world" else self.frame(l, t), cam, fov)
        return cam, fov

    def draw(self, t: float, w=480, h=270, view="player") -> np.ndarray:
        cam, fov = self.camera(t, view)
        c = Canvas(w, h, cam, fov, self.backdrop)
        c.background(self.cfg.get("floorY", 0.0))
        self._set(c, t)
        mode = "cinematic" if view == "cinematic" else "gameplay"
        glow: list = []
        post = {"brightness": 0.0, "contrast": 0.0, "saturation": 0.0, "tint": np.ones(3)}
        for l in self.plan["layers"]:
            if not choreo.alive(l, t) or (l.get("modes") and mode not in l["modes"]):
                continue
            now, t = t, choreo.own(l, t)
            fn = getattr(self, "_" + l["kind"].replace("-", "_"), None)
            if l["kind"] == "post":
                for k in ("brightness", "contrast", "saturation"):
                    post[k] += value(l["tracks"][k], t)
                post["tint"] = post["tint"] * np.array(sample(l["tracks"]["tint"], t))
            elif fn:
                fn(c, l, t, glow)
            t = now
        post["saturation"] = max(-1.0, min(1.0, post["saturation"]))
        glow.sort(key=lambda q: -q[0])
        for _, args in glow:
            c.quad(*args)
        self.last = c
        return c.finish(post)

    def _set(self, c, t):
        if "character" in self.cfg:
            J, P = self.character(t)
            for j, cf in P.items():
                col = (0.93, 0.78, 0.55) if j in ("Neck", "LeftWrist", "RightWrist", "LeftElbow", "RightElbow") else (0.20, 0.42, 0.62) if j in ("Waist", "LeftShoulder", "RightShoulder") else (0.22, 0.24, 0.30)
                for tri in box_triangles(cf, np.array(R15_SIZES[j]) * (0.92 if j[-5:] in ("Elbow", "tKnee") else 0.96)):
                    c.triangle(tri, col)
        for p in self.cfg.get("props", []):
            cf = self.binding(p["binding"], t) * CF(p.get("offset", (0, 0, 0)), euler_yxz(p.get("rotation", (0, 0, 0)))) if "binding" in p else CF(p.get("position", (0, 0, 0)), euler_yxz(p.get("rotation", (0, 0, 0))))
            if p.get("asset") and (m := self.mesh(p["asset"])):
                self._mesh(c, m, cf, p.get("scale", 1), None, 0)
            else:
                col = p.get("color", (0.5, 0.5, 0.55))
                for tri in box_triangles(cf, p.get("size", (1, 1, 1))):
                    c.triangle(tri, rgb(col) if isinstance(col, str) else col)

    def _mesh(self, c, m, cf, scale, color, emissive, opacity=1.0):
        k = np.asarray(scale, float) if np.ndim(scale) else np.full(3, float(scale))
        for part in m["parts"].values():
            V = np.asarray(part["vertices"]) * k @ cf.r.T + cf.p
            for tr in part["triangles"]:
                c.triangle(V[[q[0] for q in tr]], color if color is not None else part.get("color", (0.6, 0.6, 0.6)), emissive, opacity)

    def _sprite(self, c, glow, pos, size, roll, stretch_dir, squash, tex, uvs, tint, op, add, bias=0.0):
        R, U = c.cam.r[:, 0], c.cam.r[:, 1]
        k = 2 ** (squash * 0.8)
        hw, hh = size / 2 / k, size / 2 * k
        if stretch_dir is not None:
            d = stretch_dir - c.cam.r[:, 2] * float(stretch_dir @ c.cam.r[:, 2])
            if np.linalg.norm(d) > 1e-5:
                U = unit(stretch_dir)
                R = unit(np.cross(U, c.cam.p - pos))
        elif roll:
            a = math.radians(roll)
            R, U = R * math.cos(a) + U * math.sin(a), U * math.cos(a) - R * math.sin(a)
        P = np.array([pos - R * hw - U * hh, pos + R * hw - U * hh, pos + R * hw + U * hh, pos - R * hw + U * hh])
        glow.append((float(np.linalg.norm(pos - c.cam.p)) - bias, (P, tex, uvs, tint, op, add, bias)))

    def _burst(self, c, l, t, glow):
        tex = self.texture(l.get("asset"))
        b = self.built.get(l.get("asset"), {})
        pb = b.get("info", {}).get("playback") if b.get("status") == "ready" else None
        full = [(0, 1), (1, 1), (1, 0), (0, 0)]
        lerp = lambda keys, q: np.array([np.interp(q, [k[0] for k in keys], [np.atleast_1d(k[1])[i] for k in keys]) for i in range(np.size(keys[0][1]))])
        for born, life, o, v, rot, rs in self.particles[l["id"]]:
            age = t - born
            if age < 0 or age >= life:
                continue
            f = self.start_frames[l["id"]] if l["kind"] == "burst" else self.frame(l, born)
            if l["space"] == "local":
                f = self.frame(l, t)
            q = age / life
            wv = f.vec(v)
            pos = f.at(o) + choreo.ballistic(wv, l["acceleration"], l["drag"], age)
            uv = full
            if pb:
                n = frame_at(age, life, pb["frames"])
                r, col = divmod(n, pb["columns"])
                g = 1 / pb["columns"]
                uv = [(col * g, (r + 1) * g), ((col + 1) * g - 1e-6, (r + 1) * g), ((col + 1) * g - 1e-6, r * g), (col * g, r * g)]
            vel = choreo.ballistic(wv, l["acceleration"], l["drag"], age + 0.01) - choreo.ballistic(wv, l["acceleration"], l["drag"], age)
            op = float(lerp(l["opacity"], q)[0])
            col = lerp(l["color"], q) * (min(1.6, l["brightness"]) if l["lightEmission"] > 0.5 else 0.95)
            if tex is None:
                op *= 0.6
            self._sprite(c, glow, pos, float(lerp(l["size"], q)[0]), rot + rs * age, vel if l["orientation"] == "VelocityParallel" else None, float(lerp(l["squash"], q)[0]) if l["orientation"] != "VelocityParallel" else float(lerp(l["squash"], q)[0]),
                         tex if tex is not None else _dot(), uv, col, op, l["lightEmission"], l["zOffset"])

    _stream = _burst

    def _card(self, c, l, t, glow):
        tr = l["tracks"]
        w, h = sample(tr["size"], t)
        f = self.placed(l, t) * CF(sample(tr["move"], t))
        if l["faceCamera"]:
            f = CF(f.p, np.column_stack([c.cam.r[:, 0], c.cam.r[:, 2], -c.cam.r[:, 1]]))  # local +Y faces the camera
        a = math.radians(value(tr["spin"], t))
        X, Z = f.r[:, 0] * math.cos(a) - f.r[:, 2] * math.sin(a), f.r[:, 0] * math.sin(a) + f.r[:, 2] * math.cos(a)
        op, col = value(tr["opacity"], t), np.array(sample(tr["color"], t)) * min(2.0, value(tr["brightness"], t))
        tex = self.texture(l.get("asset"))
        add = 1.0 if l["blend"] == "additive" else 0.0
        q = choreo.cell(l, t) if tex is not None else None
        show = lambda u, v: (u * q[0] + q[1], v * q[0] + q[2]) if q else (u, v)
        n = 1 if l["faceCamera"] or max(w, h) < 3 else 4  # split so a large disk sorts correctly around a solid core
        for i in range(n):
            for j in range(n):
                u0, u1, v0, v1 = i / n, (i + 1) / n, j / n, (j + 1) / n
                P = np.array([f.p + X * (u - 0.5) * w + Z * (v - 0.5) * h for u, v in ((u0, v1), (u1, v1), (u1, v0), (u0, v0))])
                glow.append((float(np.linalg.norm(P.mean(0) - c.cam.p)), (P, tex if tex is not None else _ring(), [show(u0, v1 - 1e-6 if q else v1), show(u1 - 1e-6, v1 - 1e-6 if q else v1), show(u1 - 1e-6, v0), show(u0, v0)], col, op * (1 if tex is not None else 0.4), add, l["zOffset"] + 0.02)))

    def _shape(self, c, l, t, glow):
        tr = l["tracks"]
        s = np.array(sample(tr["size"], t))
        f = self.placed(l, t)
        f = (CF(f.p, c.cam.r) if l.get("faceCamera") else f) * CF(sample(tr["move"], t)) * CF((0, 0, 0), axis_angle(l["spinAxis"], math.radians(value(tr["spin"], t))))
        op, col, em = value(tr["opacity"], t), sample(tr["color"], t), 1.0 if l["material"] in ("Neon", "ForceField") else 0.0
        if op < 0.01 or s.max() < 0.01:
            return
        m = self.mesh(l.get("asset"))
        if m:
            self._mesh(c, m, f, s, None if l["material"] != "Neon" else col, em, op)
        elif l["shape"] == "Ball" and float(np.ptp(s)) > 1e-3 * s.max():
            for tri in _ball() * (s / 2) @ f.r.T + f.p:
                c.triangle(tri, col, em, op)
        elif l["shape"] == "Ball":
            c.sphere(f.p, s[0] / 2, col, em or (1.0 if sum(col) < 0.1 else 0), op)
        else:
            for tri in box_triangles(f, s):
                c.triangle(tri, col, em, op)

    def _piece(self, c, l, cf, size, color, mesh, em=0.0, op=1.0):
        if mesh:
            part = next(iter(mesh["parts"].values()))
            self._mesh(c, mesh, cf, np.array(size) / np.maximum(part["size"], 1e-3), color, em, op)
        elif l.get("shape") == "Ball":
            c.sphere(cf.p, size[0] / 2, color, em, op)
        else:
            for tri in box_triangles(cf, size):
                c.triangle(tri, color, em, op)

    def _orbit(self, c, l, t, glow):
        f = self.placed(l, t)
        plane = np.array(l["rotation"]).reshape(3, 3)
        base = CF(f.p, f.r @ plane.T)  # ground stays level; only the orbit plane tilts
        p = {**l, "plane": plane}
        mesh, op = self.mesh(l.get("asset")), value(l["tracks"]["opacity"], t)
        for q in l["pieces"]:
            pos, rot, k = choreo.eval_orbit(q, p, t)
            if k * op > 0.02:
                col = sample(l["tracks"]["color"], t) if "color" in l["tracks"] else l["tint"][q["c"]]
                self._piece(c, l, CF(base.at(pos), base.r @ rot), np.array(q["s"]) * k, col, mesh, 1.0 if l["material"] == "Neon" else 0, op)

    def _debris(self, c, l, t, glow):
        f, mesh = self.placed(l, t), self.mesh(l.get("asset"))
        for q in l["pieces"]:
            r = choreo.eval_piece(q, l, t - l["start"])
            if r:
                pos, rot, _, k = r
                col = sample(l["tracks"]["color"], t) if "color" in l["tracks"] else l["tint"][q["c"]]
                self._piece(c, l, CF(f.at(pos), f.r @ rot), np.array(q["s"]) * k, col, mesh, 1.0 if l["material"] == "Neon" else 0)

    def _fracture(self, c, l, t, glow):
        f, data = self.placed(l, t), self.mesh(l["asset"])
        seam, body = sample(l["tracks"]["seamColor"], t), sample(l["tracks"]["color"], t) if "color" in l["tracks"] else (0.13, 0.13, 0.16)
        by = {p["id"]: p for p in data["pieces"]} if data else {}
        for q in l["pieces"]:
            r = choreo.eval_piece(q, {**l, "gravity": l["gravity"] * q["g"]}, t - l["start"])
            if r is None:
                r = (np.array(q["o"]), np.eye(3), 1.0, np.ones(3)) if t - l["start"] < q["d"] else None
            if r is None:
                continue
            pos, rot, _, k = r
            if "normal" in l:
                off, H = choreo.half_pose(q, l, t)
                pos, rot = H @ pos + off, H @ rot
            cf = CF(f.at(pos), f.r @ rot)
            p = by.get(q["id"])
            if p:
                V = np.asarray(p["vertices"]) * l["scale"] * k @ cf.r.T + cf.p
                for tr, s in zip(p["triangles"], p["slots"]):
                    c.triangle(V[[x[0] for x in tr]], seam if s else body, 1.0 if s else 0.0)
            else:
                for tri in box_triangles(cf, np.array(q["s"]) * k):
                    c.triangle(tri, body)

    def _surface(self, c, l, t, glow):
        """The sheet and its torn pieces as plain coloured facets. `flame render` draws the paint, rims and wear."""
        f, tr = self.placed(l, t), l["tracks"]
        op, tint = value(tr["opacity"], t), np.array(sample(tr["color"], t)) * l["brightness"]
        tex = self.texture(l["asset"])
        torn = t >= min((p["release"] for p in l["patches"]), default=math.inf)
        for me in range(len(l["patches"])) if torn else [None]:
            wear = choreo.patch_wear(l["patches"][me], t)[1] if torn else 1.0
            b = l["patches"][me]["bounds"] if torn else [0, 1, 0, 1]
            u, v = (np.linspace(lo, hi, max(4, round(n * (hi - lo))) + 1) for lo, hi, n in ((b[0], b[1], 26), (b[2], b[3], 13)))
            P = choreo.eval_surface(l, t, u, v, me)[0] @ f.r.T + f.p
            mu, mv = (u[1:] + u[:-1]) / 2, (v[1:] + v[:-1]) / 2
            mine = choreo.seam_distance(l, *np.meshgrid(mu, mv, indexing="ij")).argmax(0) == me if torn else None
            for i in range(len(u) - 1):
                for j in range(len(v) - 1):
                    if torn and not mine[i, j]:
                        continue
                    col = tint if tex is None else tint * tex[int(mv[j] * tex.shape[0]) % tex.shape[0], int(mu[i] * tex.shape[1]) % tex.shape[1], :3]
                    q = P[[i, i + 1, i + 1, i], [j, j, j + 1, j + 1]]
                    c.triangle(q[[0, 1, 2]], col, 0.35, op * wear, True)
                    c.triangle(q[[0, 2, 3]], col, 0.35, op * wear, True)

    def _spine(self, c, l, t, glow):
        """The body as a chain of balls, like the runtime's default, behind the prepared head."""
        m = self.mesh(l["asset"])
        if m is None:
            return
        f, tr = self.placed(l, t), l["tracks"]
        op, tint = value(tr["opacity"], t), np.array(sample(tr["color"], t))
        body = [p for n, p in m["parts"].items() if n.startswith("body")]
        if body:
            V = np.concatenate([np.asarray(p["vertices"], float) for p in body])
            step, z = l["length"] / l["segments"], (np.arange(l["segments"]) + 0.5) * l["length"] / l["segments"]
            p, F = choreo.eval_spine(l, t, z)
            pulse, glowing = np.array(sample(tr["pulseColor"], t)), value(tr["pulseStrength"], t)
            for i, d in enumerate(z):
                near = np.abs(V[:, 2] - d) < step
                if near.any():
                    k = min(1.0, glowing * math.exp(-(((d - value(tr["pulse"], t)) / l["pulseWidth"]) ** 2)))
                    y = V[near, 1]
                    c.sphere(f.at(p[i] + F[i][:, 1] * (y.max() + y.min()) / 2), max(np.abs(V[near, 0]).max(), np.ptp(y) / 2), np.array(body[0]["color"]) * tint * (1 - k) + pulse * k, k, op)
        p, F = choreo.eval_spine(l, t, [0.0])
        head = f * CF(p[0], F[0] @ euler_yxz(sample(tr["headTurn"], t)))
        hinge = np.array(m["sockets"].get("jaw", (0, 0, 0)))
        jaw = head * CF(hinge) * CF((0, 0, 0), axis_angle((1, 0, 0), -math.radians(value(tr["jaw"], t)))) * CF(-hinge)
        for n, part in m["parts"].items():
            if n.split("-")[0] in ("head", "jaw", "glow") and "body" not in n:
                self._mesh(c, {"parts": {n: part}}, jaw if "jaw" in n else head, 1.0, np.array(part.get("color", (0.6, 0.6, 0.6))) * tint, 0.8 if n.startswith("glow") else 0.0, op)

    def _strip(self, c, glow, pts, widths, tint, op, add, tex=None, uv0=0.0):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            d = b - a
            if np.linalg.norm(d) < 1e-6:
                continue
            n = np.cross(d, c.cam.p - (a + b) / 2)
            n = unit(n) if np.linalg.norm(n) > 1e-9 else np.array([1.0, 0, 0])
            w0, w1, o = widths[i], widths[i + 1], op
            thin = 1.6 * float(np.linalg.norm((a + b) / 2 - c.cam.p)) / c.f  # below this a line would break into dots
            if max(w0, w1) < thin:
                o, w0, w1 = op * max(0.25, max(w0, w1) / thin), thin, thin
            P = np.array([a - n * w0 / 2, b - n * w1 / 2, b + n * w1 / 2, a + n * w0 / 2])
            glow.append((float(np.linalg.norm((a + b) / 2 - c.cam.p)), (P, tex if tex is not None else _cross(), [(0, 1), (0.999, 1), (0.999, 0), (0, 0)], tint, o, add, 0.05)))

    def _bolt(self, c, l, t, glow):
        tr = l["tracks"]
        f = self.placed(l, t)
        to = self.binding(l["to"], choreo.wall(l, t)).p if l.get("to") else f.at(l["toOffset"])
        op, w, rev = value(tr["opacity"], t), value(tr["width"], t), value(tr["reveal"], t)
        if op < 0.01 or rev <= 0:
            return
        for s in range(l["strands"]):
            a0, roll = bolt_start(l, s, t, f, to)
            fr = choreo.bolt_frame(a0, to)
            if fr is None:
                continue
            var = l["variants"][(int((t - l["start"]) * l["restrike"]) + s) % len(l["variants"])]
            for line in var:
                pts, ws, grow = choreo.eval_bolt(line, fr, roll, rev)
                if grow <= 0:
                    continue
                self._strip(c, glow, pts, [x * w * l["haloWidth"] * choreo.halo_end(i, len(ws)) for i, x in enumerate(ws)], sample(tr["haloColor"], t), op * l["haloOpacity"], 1.0)
                self._strip(c, glow, pts, [max(0.03, x * w * max(0.15, choreo.halo_end(i, len(ws)))) for i, x in enumerate(ws)], sample(tr["color"], t), op, 1.0)

    def _strand(self, c, l, t, glow):
        tr, f = l["tracks"], self.placed(l, t)
        to = self.binding(l["to"], choreo.wall(l, t)).p if l.get("to") else f.at(l["toOffset"])
        for run in choreo.eval_strand(l, t, f.p, to):
            self._strip(c, glow, run["p"], run["w"], np.array(sample(tr["color"], t)), value(tr["opacity"], t) * float(run["o"][0]), 1.0 if l["blend"] == "additive" else 0.0, tex=self.texture(l["asset"]))

    def _swarm(self, c, l, t, glow):
        P, seen = choreo.eval_swarm(l, t, self.placed(l, t), self.figure)
        op, col = value(l["tracks"]["opacity"], t), sample(l["tracks"]["color"], t)
        if op < 0.01:
            return
        for p, k in list(zip(P, seen))[:260]:  # the quick look draws some of them, as dots
            if k > 0.05:
                self._sprite(c, glow, p, max(0.12, l["sizeRange"][1] * k * value(l["tracks"]["size"], t)), 0.0, None, 1.0, None, None, col, op, True)

    def _river(self, c, l, t, glow):
        ts = np.linspace(max(l["start"], t - l["life"]), min(t, l["stop"]), 12)
        if ts[-1] <= ts[0]:
            return
        q = (t - ts) / l["life"]
        near = lambda keys: np.interp(q, [k[0] for k in keys], [k[1] for k in keys])
        self._strip(c, glow, np.array([self.frame(l, x).p for x in ts]), value(l["tracks"]["width"], t) * near(l["widthScale"]), np.array(l["color"][0][1]), float(near(l["opacity"]).mean()), 1.0 if l["blend"] == "additive" else 0.0, tex=self.texture(l["asset"]))

    def _ribbon(self, c, l, t, glow):
        P, UV = choreo.eval_ribbon(l, t)
        f = self.placed(l, t)
        W = P @ f.r.T + f.p
        tr = l["tracks"]
        op, col, tex = value(tr["opacity"], t), np.array(sample(tr["color"], t)) * l["brightness"], self.texture(l.get("asset"))
        add = 1.0 if l["blend"] == "additive" else 0.0
        for s in (0, 1):
            for i in range(W.shape[1] - 1):
                for j in range(W.shape[2] - 1):
                    q = W[s, [i, i + 1, i + 1, i], [j, j, j + 1, j + 1]]
                    n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
                    shade = 0.62 + 0.5 * abs(float(n @ unit(c.cam.p - q.mean(0)))) if add == 0 else 1.0
                    u = UV[s, [i, i + 1, i + 1, i], [j, j, j + 1, j + 1]]
                    glow.append((float(np.linalg.norm(q.mean(0) - c.cam.p)), (q, tex, [tuple(x) for x in u], col * shade if tex is not None else col * 0.6 * shade, op, add, 0.0)))
            if l["rimWidth"]:
                edge = W[s, :, 0 if s == 0 else -1]
                self._strip(c, glow, edge, [l["rimWidth"]] * len(edge), sample(tr["rimColor"], t), op, 1.0)

    def _chain(self, c, l, t, glow):
        f, b = self.placed(l, t), self.binding(l["to"], choreo.wall(l, t)).p
        op, col = value(l["tracks"]["opacity"], t), sample(l["tracks"]["color"], t)
        for pos, tan, roll, vis in choreo.eval_chain(l, t, f.p, b):
            if vis and op > 0.02:
                for tri in box_triangles(look_at(pos, pos + tan) * CF((0, 0, 0), axis_angle((0, 0, 1), roll)), l["linkSize"]):
                    c.triangle(tri, col, 0.3, op)

    def _trail(self, c, l, t, glow):
        n = 26
        t0 = max(l["start"], t - l["trail"])
        t1 = min(t, l["stop"])
        if t1 <= t0:
            return
        ts = np.linspace(t0, t1, n)
        A = np.array([self.frame(l, x).p for x in ts])
        B = np.array([self.binding(l["to"], choreo.wall(l, x)).p for x in ts])
        tex, add = self.texture(l.get("asset")), 1.0 if l["blend"] == "additive" else 0.0
        lerp = lambda keys, q: np.array([np.interp(q, [k[0] for k in keys], [np.atleast_1d(k[1])[i] for k in keys]) for i in range(np.size(keys[0][1]))])
        for i in range(n - 1):
            q = (t - ts[i]) / l["trail"]
            P = np.array([A[i], A[i + 1], B[i + 1], B[i]])
            glow.append((float(np.linalg.norm(P.mean(0) - c.cam.p)), (P, tex, [(1 - i / n, 0), (1 - (i + 1) / n, 0), (1 - (i + 1) / n, 1), (1 - i / n, 1)], lerp(l["color"], q), float(lerp(l["opacity"], q)[0]), add, 0.0)))

    def _light(self, c, l, t, glow):
        """Lights only tint the floor and set here; the real falloff is Roblox's."""
        f = self.placed(l, t)
        r, b = value(l["tracks"]["range"], t), value(l["tracks"]["brightness"], t)
        if r <= 0 or b <= 0:
            return
        y = self.cfg.get("floorY", 0.0)
        h = f.p[1] - y
        if 0 <= h < r:
            R = math.sqrt(r * r - h * h)
            P = np.array([[f.p[0] + sx * R, y + 0.03, f.p[2] + sz * R] for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))])
            glow.append((1e6, (P, _dot(), [(0, 1), (0.999, 1), (0.999, 0), (0, 0)], sample(l["tracks"]["color"], t), min(0.45, b * 0.07), 1.0, 0.1)))


def _ball(n=14):
    """Triangles of a unit sphere, for stretched balls."""
    a = np.linspace(0, 2 * math.pi, 2 * n + 1)
    b = np.linspace(-math.pi / 2, math.pi / 2, n + 1)
    v = lambda i, j: (math.cos(b[j]) * math.cos(a[i]), math.sin(b[j]), math.cos(b[j]) * math.sin(a[i]))
    return np.array([t for i in range(2 * n) for j in range(n) for t in ((v(i, j), v(i, j + 1), v(i + 1, j + 1)), (v(i, j), v(i + 1, j + 1), v(i + 1, j)))])


def bolt_start(l, s, t, f: CF, to):
    """Strands begin on a circle of `fromRadius` around the source, rotated by the sweep track."""
    n = l["strands"]
    a = math.radians(l["strandSpread"] * s / n + value(l["tracks"]["sweep"], t)) + 0.6 * math.sin(s * 2.4)
    if l["fromRadius"] <= 0:
        return f.p, a
    return f.at((math.cos(a) * l["fromRadius"], 0, math.sin(a) * l["fromRadius"])), a


def path_pose(l, t) -> CF:
    """Position along a drive path, facing its travel and banking into turns. Its end stays, but someone who hovers keeps hovering."""
    c, now, t = l["tracks"]["keys"], t, min(t, l["finish"])
    p, h = np.array(sample(c, t)), 1 / 60
    v = np.array(sample(c, t + h)) - np.array(sample(c, t - h))
    turn = euler_yxz(sample(l["tracks"]["turn"], t))
    if l.get("hover"):
        o, r = choreo.hover(l["hover"], now)
        k = value(l["tracks"]["hoverAmount"], t)
        p, turn = p + np.array(o) * k, turn @ euler_yxz([x * k for x in r])
    if not l["face"] or np.linalg.norm(v) < 1e-5:
        return CF(p, turn)
    a = np.array(sample(c, t + 6 * h)) + np.array(sample(c, t - 6 * h)) - 2 * p
    r = look_at((0, 0, 0), v).r
    side = float(a @ r[:, 0]) / (6 * h) ** 2
    return CF(p, r @ axis_angle((0, 0, 1), -max(-0.7, min(0.7, side * 0.01 * l["bank"]))) @ turn)


def directed_camera(l, t, frame: CF, base: CF, base_fov: float, shake_scale=1.0) -> tuple[CF, float]:
    tr = l["tracks"]
    w = value(tr["weight"], min(t, l["finish"] - 0.26))  # in a game the last quarter second gives the camera back to the player; a picture stays in the shot
    cam = look_at(frame.at(sample(tr["position"], t)), frame.at(sample(tr["lookAt"], t)))
    dx, dy, roll = choreo.shake_offset(t, value(tr["shake"], t) * shake_scale)
    pitch, yaw = choreo.shake_turn(t, value(tr["shakeTurn"], t) * shake_scale)
    if l.get("handheld"):
        a, b, c = choreo.handheld(t, l["handheld"])
        pitch, yaw, roll = pitch + a, yaw + b, roll + c
    cam = cam * CF((dx, dy, 0), axis_angle((0, 0, 1), math.radians(value(tr["roll"], t) + roll))) * CF((0, 0, 0), euler_yxz((pitch, yaw, 0)))
    out = CF(base.p + (cam.p - base.p) * w, motion.slerp_matrix(base.r, cam.r, w))
    return out, base_fov + (value(tr["fov"], t) - base_fov) * w


_cache: dict = {}


def _dot():
    if "dot" not in _cache:
        from .textures import grid
        x, y = grid(64)
        a = np.clip(1 - np.hypot(x, y), 0, 1) ** 1.5
        _cache["dot"] = np.dstack([np.ones((64, 64, 3)), a]).astype(np.float32)
    return _cache["dot"]


def _ring():
    if "ring" not in _cache:
        from .textures import grid
        x, y = grid(64)
        r = np.hypot(x, y)
        _cache["ring"] = np.dstack([np.ones((64, 64, 3)), np.exp(-((r - 0.75) / 0.12) ** 2)]).astype(np.float32)
    return _cache["ring"]


def _cross():
    if "x" not in _cache:
        v = np.abs((np.arange(32) + 0.5) / 16 - 1)
        a = np.clip(np.exp(-(v / 0.45) ** 2) * (1 - v**4), 0, 1)
        _cache["x"] = np.dstack([np.ones((32, 4, 3)), np.repeat(a[:, None], 4, 1)]).astype(np.float32)
    return _cache["x"]
