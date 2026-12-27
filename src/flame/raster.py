"""A small software compositor for schematic previews: a depth buffer, textured quads, a floor and flat-shaded solids.

It exists to judge timing, placement and readability offline. It does not imitate Roblox lighting or bloom.
"""
from __future__ import annotations

import math

import numpy as np

from .xform import CF

LIGHT = np.array([-0.45, 0.8, 0.40])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


class Canvas:
    def __init__(self, w: int, h: int, cam: CF, fov: float, stage: str = "dusk"):
        self.w, self.h, self.cam = w, h, cam
        self.f = h / 2 / math.tan(math.radians(fov) / 2)
        self.z = np.full((h, w), np.inf, np.float32)
        self.img = np.zeros((h, w, 3), np.float32)
        self.stage = stage
        self.exposure = 1.0
        self.additive_area = 0.0
        self.light, self.shade = LIGHT, 0.36  # where the light comes from, and how bright its far side stays

    def project(self, P):
        q = (np.asarray(P, float) - self.cam.p) @ self.cam.r
        z = -q[..., 2]
        s = self.f / np.maximum(z, 1e-3)
        return np.stack([self.w / 2 + q[..., 0] * s, self.h / 2 - q[..., 1] * s, z], -1)

    def background(self, floor_y: float | None = 0.0, post=None):
        top, bot, near, far = {"dusk": ((0.05, 0.06, 0.12), (0.16, 0.17, 0.26), (0.17, 0.17, 0.21), (0.13, 0.14, 0.20)),
                               "day": ((0.42, 0.60, 0.82), (0.78, 0.85, 0.92), (0.52, 0.55, 0.50), (0.68, 0.74, 0.76)),
                               "studio": ((0.45,) * 3, (0.45,) * 3, (0.45,) * 3, (0.45,) * 3),
                               "moon": ((0.03, 0.06, 0.12), (0.13, 0.21, 0.27), (0.12, 0.16, 0.16), (0.10, 0.17, 0.22)),
                               "night": ((0.012, 0.014, 0.03), (0.04, 0.045, 0.08), (0.07, 0.07, 0.10), (0.04, 0.045, 0.08))}[self.stage]
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32) + 0.5
        d = np.stack([(xx - self.w / 2) / self.f, (self.h / 2 - yy) / self.f, -np.ones_like(xx)], -1) @ self.cam.r.T.astype(np.float32)
        k = np.clip(d[..., 1] / np.linalg.norm(d, axis=-1) * 2.2, 0, 1)[..., None]
        self.img = np.array(bot, np.float32) * (1 - k) + np.array(top, np.float32) * k
        if floor_y is None or self.stage == "studio":
            return
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (floor_y - self.cam.p[1]) / d[..., 1]
        hit = (t > 0) & (t < 400)
        x, z = self.cam.p[0] + d[..., 0] * t, self.cam.p[2] + d[..., 2] * t
        px = np.maximum(t / self.f, 1e-4)
        line = np.zeros_like(x)
        for step, g in ((4, 0.10), (16, 0.16)):
            for c in (x, z):
                q = np.abs((c / step + 0.5) % 1 - 0.5) * step
                line = np.maximum(line, g * np.clip(1.4 - q / (px * 1.2 + 0.015), 0, 1))
        fog = np.clip(t / 170, 0, 1)[..., None] ** 0.8
        col = (np.array(near, np.float32) + line[..., None]) * (1 - fog) + np.array(far, np.float32) * fog
        self.img[hit] = col[hit]
        self.z[hit] = t[hit] * 1.0

    def _box(self, s):
        x0, x1 = max(0, int(math.floor(s[:, 0].min()))), min(self.w, int(math.ceil(s[:, 0].max())) + 1)
        y0, y1 = max(0, int(math.floor(s[:, 1].min()))), min(self.h, int(math.ceil(s[:, 1].max())) + 1)
        return x0, x1, y0, y1

    def _bary(self, s, box):
        x0, x1, y0, y1 = box
        yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
        (ax, ay, _), (bx, by, _), (cx, cy, _) = s
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            return None
        a = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        b = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        return a, b, 1 - a - b

    def triangle(self, P, color, emissive=0.0, opacity=1.0, two_sided=False):
        s = self.project(P)
        if s[:, 2].min() < 0.1:
            return
        n = np.cross(P[1] - P[0], P[2] - P[0])
        L = np.linalg.norm(n)
        if L < 1e-12:
            return
        n = n / L
        if n @ (self.cam.p - P[0]) < 0:
            if not two_sided:
                return
            n = -n
        box = self._box(s)
        if box[0] >= box[1] or box[2] >= box[3]:
            return
        w = self._bary(s, box)
        if w is None:
            return
        a, b, c = w
        inside = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
        z = 1 / np.maximum(1e-9, a / s[0, 2] + b / s[1, 2] + c / s[2, 2])
        zb = self.z[box[2]:box[3], box[0]:box[1]]
        m = inside & (z < zb)
        lit = emissive + (1 - emissive) * (self.shade + (1 - self.shade) * max(0.0, float(n @ self.light)))
        im = self.img[box[2]:box[3], box[0]:box[1]]
        im[m] = im[m] * (1 - opacity) + np.asarray(color, np.float32) * lit * opacity
        if opacity > 0.6:
            zb[m] = z[m]

    def mesh(self, P, T, C, E=None):
        """Many triangles at once: points, triangles, a colour for every point that already has its light (see `lit`)."""
        P, T, C = self._ahead(np.asarray(P, float), np.asarray(T), np.asarray(C))
        s = self.project(P)
        q = s[T]
        x0, x1 = np.floor(q[..., 0].min(1)), np.ceil(q[..., 0].max(1))
        y0, y1 = np.floor(q[..., 1].min(1)), np.ceil(q[..., 1].max(1))
        turn = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])
        ok = (q[..., 2].min(1) > 0.1) & (turn < -1e-9) & (x1 > 0) & (y1 > 0) & (x0 < self.w) & (y0 < self.h)
        if not ok.any():
            return
        q, T, turn = q[ok], T[ok], turn[ok]
        x0, x1 = np.clip(x0[ok], 0, self.w - 1).astype(int), np.clip(x1[ok], 0, self.w - 1).astype(int)
        y0, y1 = np.clip(y0[ok], 0, self.h - 1).astype(int), np.clip(y1[ok], 0, self.h - 1).astype(int)
        wide = x1 - x0 + 1
        many = wide * (y1 - y0 + 1)
        cuts = np.append(np.searchsorted(np.cumsum(many), np.arange(0, many.sum(), 1_500_000)), len(many))
        for a, b in zip(cuts[:-1], cuts[1:]):  # in pieces, so that big triangles do not eat the memory
            if a >= b:
                continue
            m = many[a:b]
            k = np.repeat(np.arange(a, b), m)
            i = np.arange(m.sum()) - np.repeat(np.cumsum(m) - m, m)
            px, py = x0[k] + i % wide[k], y0[k] + i // wide[k]
            A, B, D = q[k, 0], q[k, 1], q[k, 2]
            X, Y = px + 0.5, py + 0.5
            w0 = ((B[:, 0] - X) * (D[:, 1] - Y) - (D[:, 0] - X) * (B[:, 1] - Y)) / turn[k]
            w1 = ((D[:, 0] - X) * (A[:, 1] - Y) - (A[:, 0] - X) * (D[:, 1] - Y)) / turn[k]
            w2 = 1 - w0 - w1
            on = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
            k, px, py = k[on], px[on], py[on]
            w = np.stack([w0[on] / q[k, 0, 2], w1[on] / q[k, 1, 2], w2[on] / q[k, 2, 2]], 1)
            z = 1 / w.sum(1)
            front = z < self.z[py, px]
            k, px, py, w, z = k[front], px[front], py[front], w[front], z[front]
            o = np.argsort(-z, kind="stable")  # the nearest is written last
            k, px, py, w, z = k[o], px[o], py[o], w[o], z[o]
            self.img[py, px] = ((w * z[:, None])[..., None] * C[T[k]]).sum(1)
            self.z[py, px] = z

    def _ahead(self, P, T, C, near=0.12):
        """Cuts off what lies behind the camera."""
        z = (self.cam.p - P) @ self.cam.r[:, 2]
        back = z[T] < near
        n = back.sum(1)
        if not n.any():
            return P, T, C
        new, col, tri = [], [], []
        for t, b in zip(T[(n == 1) | (n == 2)], back[(n == 1) | (n == 2)]):
            out = []
            for i in range(3):
                a, c = t[i], t[(i + 1) % 3]
                if not b[i]:
                    out.append((P[a], C[a]))
                if b[i] != b[(i + 1) % 3]:
                    k = (near * 1.01 - z[a]) / (z[c] - z[a])
                    out.append((P[a] + (P[c] - P[a]) * k, C[a] + (C[c] - C[a]) * k))
            m = len(P) + len(new)
            new += [p for p, _ in out]
            col += [c for _, c in out]
            tri += [(m, m + i, m + i + 1) for i in range(1, len(out) - 1)]
        T = T[n == 0]
        return (np.concatenate([P, new]), np.concatenate([T, tri]), np.concatenate([C, col])) if new else (P, T, C)

    def lit(self, N, color, glow=0.0) -> np.ndarray:
        """The colour of points that face N in this canvas' light."""
        k = glow + (1 - glow) * (self.shade + (1 - self.shade) * np.maximum(0.0, N @ self.light))
        return np.asarray(color, np.float32) * k[:, None].astype(np.float32)

    def sphere(self, c, r, color, emissive=0.0, opacity=1.0):
        s = self.project(np.asarray(c)[None])[0]
        if s[2] < r + 0.1 or r <= 0 or opacity <= 0:
            return
        R = self.f * r / math.sqrt(max(1e-6, s[2] ** 2 - r * r))
        x0, x1, y0, y1 = max(0, int(s[0] - R - 2)), min(self.w, int(s[0] + R + 2)), max(0, int(s[1] - R - 2)), min(self.h, int(s[1] + R + 2))
        if x0 >= x1 or y0 >= y1:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
        q = np.hypot(xx - s[0], yy - s[1]) / R
        cov = np.clip((1 - q) * R + 0.5, 0, 1)
        nz = np.sqrt(np.clip(1 - q * q, 0, 1))
        z = s[2] - r * nz
        n = ((xx - s[0]) / R)[..., None] * self.cam.r[:, 0] - ((yy - s[1]) / R)[..., None] * self.cam.r[:, 1] + nz[..., None] * self.cam.r[:, 2]
        lit = emissive + (1 - emissive) * (self.shade + (1 - self.shade) * np.clip(n @ self.light, 0, 1))
        zb = self.z[y0:y1, x0:x1]
        m = (z < zb) & (cov > 0)
        im = self.img[y0:y1, x0:x1]
        a = (cov * opacity)[..., None]
        im[m] = (im * (1 - a) + np.asarray(color, np.float32) * lit[..., None] * a)[m]
        if opacity > 0.6:
            mm = m & (cov > 0.5)
            zb[mm] = z[mm]

    def quad(self, P, tex, uv, tint, opacity, additive: float, bias: float = 0.0):
        """Four corners in order. uv may exceed 0..1 in U; the texture wraps there and clamps in V."""
        if opacity <= 0.003:
            return
        if uv is None:  # one plain colour: any corner of the picture will do
            uv = [(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)]
        s = self.project(P)
        if s[:, 2].min() < 0.15:
            return
        if s[:, 0].max() < 0 or s[:, 0].min() > self.w or s[:, 1].max() < 0 or s[:, 1].min() > self.h:
            return
        for tri in ((0, 1, 2), (0, 2, 3)):
            q = s[list(tri)]
            box = self._box(q)
            if box[0] >= box[1] or box[2] >= box[3]:
                continue
            w = self._bary(q, box)
            if w is None:
                continue
            a, b, c = w
            inside = (a >= 0) & (b >= 0) & (c >= 0) if tri == (0, 1, 2) else (a >= 0) & (b > 0) & (c >= 0)
            iz = a / q[0, 2] + b / q[1, 2] + c / q[2, 2]
            z = 1 / np.maximum(1e-9, iz)
            m = inside & (z - bias < self.z[box[2]:box[3], box[0]:box[1]])
            if not m.any():
                continue
            zz = z[m]
            pw = [(w_[m] / q[i, 2]) * zz for i, w_ in enumerate((a, b, c))]
            U = sum(p * uv[t][0] for p, t in zip(pw, tri))
            V = sum(p * uv[t][1] for p, t in zip(pw, tri))
            if tex is None:
                rgb, al = np.ones((len(zz), 3), np.float32), np.ones(len(zz), np.float32)
            else:
                u = np.array([uv[t] for t in tri])
                texels = _area(u[1] - u[0], u[2] - u[0]) * tex.shape[0] * tex.shape[1]
                pixels = _area(q[1] - q[0], q[2] - q[0])
                rgb, al = _sample(self._mip(tex, texels / max(pixels, 1e-6)), U, V)
            al = np.clip(al * opacity, 0, 1)[:, None]
            col = rgb * np.asarray(tint, np.float32)
            im = self.img[box[2]:box[3], box[0]:box[1]]
            im[m] = im[m] * (1 - al * (1 - additive)) + col * al
            self.additive_area += float(al.sum())

    _mips: dict = {}

    def _mip(self, tex, ratio: float):
        """A smaller copy when many texels share a pixel, as a game engine does. Averages in premultiplied alpha."""
        level = int(max(0, 0.5 * np.log2(max(ratio, 1e-9)) + 0.25))
        if level < 1 or min(tex.shape[:2]) < 8:
            return tex
        chain = self._mips.get(id(tex))
        if chain is None or chain[0] is not tex:
            chain = self._mips[id(tex)] = [tex]
        while len(chain) <= level and min(chain[-1].shape[:2]) >= 8 and not (chain[-1].shape[0] % 2 or chain[-1].shape[1] % 2):
            t = chain[-1]
            pm = np.concatenate([t[..., :3] * t[..., 3:], t[..., 3:]], -1)
            pm = pm.reshape(t.shape[0] // 2, 2, t.shape[1] // 2, 2, 4).mean((1, 3))
            rgb = np.where(pm[..., 3:] > 1e-4, pm[..., :3] / np.maximum(pm[..., 3:], 1e-4), t[::2, ::2, :3])
            chain.append(np.concatenate([rgb, pm[..., 3:]], -1).astype(np.float32))
        return chain[min(level, len(chain) - 1)]

    def finish(self, post=None) -> np.ndarray:
        im = self.img
        if post:
            im = (im - 0.5) * (1 + post["contrast"]) + 0.5 + post["brightness"]
            g = im.mean(-1, keepdims=True)
            im = (g + (im - g) * (1 + post["saturation"])) * np.asarray(post["tint"], np.float32)
        return (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8)


def _area(a, b) -> float:
    return abs(float(a[0] * b[1] - a[1] * b[0]))


def _sample(tex, U, V):
    """Bilinear with wrap in U and clamp in V."""
    h, w = tex.shape[:2]
    x, y = (U % 1.0) * w - 0.5, np.clip(V, 0, 1) * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    y1, y0 = np.clip(y0 + 1, 0, h - 1), np.clip(y0, 0, h - 1)
    a, b, c, d = tex[y0, x0 % w], tex[y0, (x0 + 1) % w], tex[y1, x0 % w], tex[y1, (x0 + 1) % w]
    t = (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
    return t[:, :3], t[:, 3]


def box_triangles(cf: CF, size):
    x, y, z = (np.asarray(size, float) / 2)
    v = np.array([(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) @ cf.r.T + cf.p
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        yield v[[f[0], f[1], f[2]]]
        yield v[[f[0], f[2], f[3]]]
