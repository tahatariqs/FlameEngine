"""The buyer's own game: what it is made of, so that what Flame makes looks as if it had always been there. Reads a place file (.rbxl, .rbxlx, .rbxm, .rbxmx), a Rojo folder, or what a small
script says that runs in an open Studio place. It counts materials, colours, meshes and studs, finds the light, the people and the named models, and says which of four styles that is.
Nothing is changed in the game and nothing leaves the computer. What was found is kept in the project's flame.json, and every module may read it with `known(root)`."""
from __future__ import annotations

import json
import math
import re
import struct
from collections import Counter
from pathlib import Path

from .core import FlameError, read_json, write_json

VERSION = 4  # of the brush and the bodies
STYLES = {
    "anime": {"about": "painted, hard edges between flat tones, strong glow, drawn impact frames", "brush": {}, "stone": None, "glow": 1.0, "drawn": True},
    "realistic": {"about": "soft edges and many tones, less glow, true colours, real materials, no drawn frames and no inverted flashes", "brush": {"soft": 0.13}, "stone": None, "glow": 0.62, "drawn": False, "calm": 0.30},
    "lowpoly": {"about": "clear facets, flat colours without texture, smooth plastic, chunky pieces", "brush": {"facets": 22}, "body": {"facets": 26}, "stone": "SmoothPlastic", "glow": 0.85, "drawn": True, "facets": "flat"},
    "voxel": {"about": "cubes and studs, as in classic Roblox: monsters, water and stones are built of cubes, bright plastic, square pixels in every picture", "brush": {"pixels": 32}, "body": {"cubes": 44}, "stone": "Plastic", "glow": 0.85, "drawn": True, "facets": "cubes", "bricks": True},
}
CALLED = {"studs": "voxel", "stud": "voxel", "blocky": "voxel", "classic": "voxel", "low-poly": "lowpoly", "low poly": "lowpoly", "cartoon": "lowpoly", "real": "realistic", "photoreal": "realistic"}
MATERIALS = {256: "Plastic", 272: "SmoothPlastic", 288: "Neon", 512: "Wood", 528: "WoodPlanks", 784: "Marble", 788: "Basalt", 800: "Slate", 804: "CrackedLava", 816: "Concrete", 820: "Limestone", 832: "Granite", 836: "Pavement", 848: "Brick", 864: "Pebble",
             880: "Cobblestone", 896: "Rock", 912: "Sandstone", 1040: "CorrodedMetal", 1056: "DiamondPlate", 1072: "Foil", 1088: "Metal", 1280: "Grass", 1284: "LeafyGrass", 1296: "Sand", 1312: "Fabric", 1328: "Snow", 1344: "Mud", 1360: "Ground", 1376: "Asphalt", 1392: "Salt",
             1536: "Ice", 1552: "Glacier", 1568: "Glass", 1584: "ForceField", 2048: "Water"}
SOLIDS = ("Part", "MeshPart", "WedgePart", "CornerWedgePart", "TrussPart", "UnionOperation", "SpawnLocation", "Seat", "VehicleSeat")
WANT = ("Name", "Material", "Color3uint8", "Color", "size", "Size", "TopSurface", "ClockTime", "TimeOfDay", "Ambient", "OutdoorAmbient", "Technology", "Brightness", "Transparency", "CFrame", "shape", "Shape")
MOST = 96 << 20  # bytes of a place file that are looked at

SNIPPET = """-- Reads the style of the open place and prints one line for Flame. It changes nothing.
local H, L = game:GetService("HttpService"), game:GetService("Lighting")
local o = { parts = {}, classes = {}, humanoids = {}, models = {}, lighting = { ClockTime = L.ClockTime, Ambient = "#" .. L.Ambient:ToHex(), OutdoorAmbient = "#" .. L.OutdoorAmbient:ToHex(), Brightness = L.Brightness } }
local rows, n = {}, 0
for _, x in workspace:GetDescendants() do
	o.classes[x.ClassName] = (o.classes[x.ClassName] or 0) + 1
	if x:IsA("BasePart") and not x:IsA("Terrain") and x.Transparency < 0.9 then
		local k = x.ClassName .. "|" .. x.Material.Name .. "|#" .. x.Color:ToHex() .. "|" .. (x.TopSurface == Enum.SurfaceType.Studs and "1" or "0")
		local s = { x.Size.X, x.Size.Y, x.Size.Z }
		table.sort(s)
		local r = rows[k] or { 0, 0, 0 }
		rows[k] = { r[1] + 1, r[2] + s[2] * s[3], math.max(r[3], if x.Size.Y <= s[2] and x.Size.Y < 0.4 * s[3] then x.Size.X * x.Size.Z else 0) }
	elseif x:IsA("Humanoid") and x.Parent and #o.humanoids < 40 then
		table.insert(o.humanoids, x.Parent.Name)
	elseif x:IsA("Model") and #o.models < 60 and x.Parent and (x.Parent == workspace or x.Parent:IsA("Folder")) then
		table.insert(o.models, x.Name)
	end
end
for k, r in rows do
	n += 1
	if n <= 1500 then
		table.insert(o.parts, { k, r[1], math.floor(r[2]), math.floor(r[3]) })
	end
end
print("FLAME-GAME " .. H:JSONEncode(o))
"""


# --- place files -------------------------------------------------------------------------------------------------------
def _lz4(b: bytes, size: int, most: int | None = None) -> bytes:
    """An LZ4 block; stops after `most` bytes."""
    out, i, n, stop = bytearray(), 0, len(b), min(size, most or size)
    while i < n and len(out) < stop:
        token = b[i]
        i += 1
        run = token >> 4
        if run == 15:
            while True:
                q = b[i]
                i += 1
                run += q
                if q != 255:
                    break
        out += b[i:i + run]
        i += run
        if i >= n:
            break
        back = b[i] | b[i + 1] << 8
        i += 2
        long = token & 15
        if long == 15:
            while True:
                q = b[i]
                i += 1
                long += q
                if q != 255:
                    break
        long += 4
        if not back or back > len(out):
            raise ValueError("broken block")
        a = len(out) - back
        if back >= long:
            out += out[a:a + long]
        else:
            seg = bytes(out[a:])
            out += (seg * (long // back + 1))[:long]
    return bytes(out)


def _woven(b, at, n, kind):
    """`n` numbers whose bytes are stored in four runs."""
    import numpy as np
    q = np.frombuffer(b, np.uint8, 4 * n, at).reshape(4, n).astype(np.uint32)
    v = q[0] << 24 | q[1] << 16 | q[2] << 8 | q[3]
    if kind == "f":
        v = (v >> 1) | (v << 31).astype(np.uint32)
        return v.astype(np.uint32).view(np.float32)
    if kind == "i":
        return ((v >> 1).astype(np.int64)) ^ -(v & 1).astype(np.int64)
    return v


def _binary(data: bytes) -> list[dict]:
    """The things of a binary place or model file, with the few properties a style needs."""
    import numpy as np
    from . import theirs
    if data[:14] != b"<roblox!\x89\xff\r\n\x1a\n":
        raise ValueError("no Roblox file")
    at, kinds, things, unread = 32, {}, {}, 0
    while at + 16 <= len(data):
        name, packed, size = data[at:at + 4], *struct.unpack_from("<II", data, at + 4)
        body = data[at + 16:at + 16 + (packed or size)]
        at += 16 + (packed or size)
        if name == b"END\0":
            break
        if name not in (b"INST", b"PROP", b"PRNT"):
            continue
        if packed and body[:4] == b"\x28\xb5\x2f\xfd":  # zstd
            try:
                from compression import zstd
                body = zstd.decompress(body)
            except ImportError:
                unread += 1
                continue
        elif packed:
            if name == b"PROP":
                head = _lz4(body, size, 80)
                n = struct.unpack_from("<I", head, 4)[0]
                if head[8:8 + n].decode("latin1") not in WANT:
                    continue
            body = _lz4(body, size)
        if name == b"INST":
            k, n = struct.unpack_from("<II", body)
            cls = body[8:8 + n].decode("latin1")
            count = struct.unpack_from("<I", body, 9 + n)[0]
            ids = _woven(body, 13 + n, count, "i").cumsum()
            kinds[k] = (cls, ids)
            for i in ids:
                things[int(i)] = {"class": cls}
        elif name == b"PROP":
            k, n = struct.unpack_from("<II", body)
            prop, t, p = body[8:8 + n].decode("latin1"), body[8 + n], 9 + n
            if prop not in WANT or k not in kinds:
                continue
            ids = kinds[k][1]
            c = len(ids)
            if t == 1:
                vals = []
                for _ in range(c):
                    m = struct.unpack_from("<I", body, p)[0]
                    vals.append(body[p + 4:p + 4 + m].decode("utf-8", "replace"))
                    p += 4 + m
            elif t == 4:
                vals = _woven(body, p, c, "f").tolist()
            elif t == 0x0C:
                q = [_woven(body, p + 4 * c * j, c, "f") for j in range(3)]
                vals = [_hex([255 * float(q[j][i]) for j in range(3)]) for i in range(c)]
            elif t == 0x0E:
                q = [_woven(body, p + 4 * c * j, c, "f") for j in range(3)]
                vals = [tuple(float(q[j][i]) for j in range(3)) for i in range(c)]
            elif t == 0x10:
                turns = []
                for _ in range(c):
                    k_, p = body[p], p + 1
                    if k_:
                        turns.append(theirs.basic(k_))
                    else:
                        turns.append(np.frombuffer(body, "<f4", 9, p).reshape(3, 3).astype(float))
                        p += 36
                q = [_woven(body, p + 4 * c * j, c, "f") for j in range(3)]
                vals = [(tuple(float(q[j][i]) for j in range(3)), turns[i]) for i in range(c)]
            elif t == 0x12:
                vals = _woven(body, p, c, "u").tolist()
            elif t == 0x1A:
                vals = [_hex([body[p + i], body[p + c + i], body[p + 2 * c + i]]) for i in range(c)]
            else:
                continue
            for i, v in zip(ids, vals):
                things[int(i)][prop] = v
        else:
            n = struct.unpack_from("<I", body, 1)[0]
            a, b = _woven(body, 5, n, "i").cumsum(), _woven(body, 5 + 4 * n, n, "i").cumsum()
            for i, j in zip(a, b):
                if int(i) in things:
                    things[int(i)]["parent"] = things.get(int(j))
    out = list(things.values())
    if unread:
        out.append({"class": "?", "unread": unread})
    return out


def _hex(c) -> str:
    return "#" + "".join(f"{max(0, min(255, round(float(v)))):02X}" for v in c)


def _xml(data: bytes) -> list[dict]:
    from xml.etree import ElementTree
    if b"<!DOCTYPE" in data[:4096] or b"<!ENTITY" in data:
        raise ValueError("unexpected XML")
    out = []

    def walk(e, parent):
        for q in e.findall("Item"):
            x = {"class": q.get("class", ""), "parent": parent}
            for v in q.find("Properties") if q.find("Properties") is not None else ():
                n = v.get("name")
                if n not in WANT:
                    continue
                if v.tag == "Vector3":
                    x[n] = tuple(float(v.findtext(a, "0")) for a in "XYZ")
                elif v.tag == "CoordinateFrame":
                    x[n] = (tuple(float(v.findtext(a, "0")) for a in "XYZ"), [[float(v.findtext(f"R{i}{j}", "1" if i == j else "0")) for j in range(3)] for i in range(3)])
                elif v.tag == "Color3":
                    x[n] = _hex([255 * float(v.findtext(a, "0")) for a in "RGB"]) if v.find("R") is not None else _hex([int(v.text or 0) >> s & 255 for s in (16, 8, 0)])
                elif v.tag == "Color3uint8":
                    x[n] = _hex([int(v.text or 0) >> s & 255 for s in (16, 8, 0)])
                elif v.tag == "string":
                    x[n] = v.text or ""
                else:
                    try:
                        x[n] = float(v.text) if "." in (v.text or "") else int(v.text)
                    except (TypeError, ValueError):
                        pass
            out.append(x)
            walk(q, x)
    walk(ElementTree.fromstring(data), None)
    return out


def _models(folder: Path) -> list[Path]:
    skip = {"node_modules", ".git", "Packages", "dist", "build", ".flame"}
    out = []
    for f in sorted(folder.rglob("*")):
        if not skip & set(f.relative_to(folder).parts) and f.suffix.lower() in (".rbxl", ".rbxlx", ".rbxm", ".rbxmx") and f.is_file():
            out.append(f)
    return sorted(out, key=lambda f: (f.suffix.lower() not in (".rbxl", ".rbxlx"), -f.stat().st_size))[:60]


def read(path) -> dict:
    """What a place file, a model file or a game folder is made of, counted: the same numbers the Studio script prints."""
    p = Path(path).expanduser()
    if not p.exists():
        raise FlameError(f"{p} does not exist.", "missing-file", str(p), "Give a place file (.rbxl, .rbxlx), a folder with model files, or run: flame game --snippet")
    files, things, used, room, left_out = ([p] if p.is_file() else _models(p)), [], [], MOST, []
    for f in files:
        if f.stat().st_size > room:
            left_out.append(f.name)
            continue
        data = f.read_bytes()
        room -= len(data)
        try:
            things += _binary(data) if data[:8] == b"<roblox!" else _xml(data)
            used.append(f.name)
        except Exception as e:  # noqa: BLE001 - a file of somebody else's; say so and go on with the others
            left_out.append(f"{f.name} ({type(e).__name__})")
    if not used:
        raise FlameError(f"There is nothing to read in {p}" + (f": {', '.join(left_out[:4])}." if left_out else "."), "nothing-to-read", str(p), "Save the place as a file (File > Save to File) and give that, run `flame game --snippet` for an open place, or name the style: flame game --style realistic")
    rows: dict[str, list] = {}
    people, models, light = [], [], {}
    from .theirs import pieces
    for x in things:
        c = x["class"]
        up = x.get("parent") or {}
        if c == "Lighting":
            light = {k: x[k] for k in ("ClockTime", "Ambient", "OutdoorAmbient", "Brightness") if k in x}
            if "TimeOfDay" in x and "ClockTime" not in light and (m := re.match(r"(\d+):(\d+)", str(x["TimeOfDay"]))):
                light["ClockTime"] = int(m[1]) + int(m[2]) / 60
        elif c == "Humanoid" and up.get("Name"):
            people.append(up["Name"])
        elif c == "Model" and x.get("Name") and up.get("class") in (None, "Workspace", "Folder"):
            models.append(x["Name"])
        elif c in SOLIDS and x.get("Transparency", 0) < 0.9:
            size = x.get("size") or x.get("Size") or (4, 1, 2)
            s = sorted(size)
            k = "|".join((c, MATERIALS.get(int(x.get("Material", 256)), "Plastic"), x.get("Color3uint8") or x.get("Color") or "#A3A2A5", "1" if x.get("TopSurface") == 3 else "0"))
            r = rows.setdefault(k, [0, 0.0, 0.0])
            r[0] += 1
            r[1] += s[1] * s[2]
            r[2] = max(r[2], size[0] * size[2] if size[1] <= s[1] and size[1] < 0.4 * s[2] else 0)
    return {"parts": [[k, r[0], round(r[1]), round(r[2])] for k, r in rows.items()], "classes": dict(Counter(x["class"] for x in things)), "humanoids": people[:40], "models": models[:60], "lighting": light, "files": used[:8], **({"leftOut": left_out[:8]} if left_out else {}), "pieces": pieces(things, SOLIDS)}


def heard(text: str) -> dict:
    """The line the Studio script printed, wherever it was copied from."""
    i = text.find("FLAME-GAME")
    q = text[i + 10:].strip() if i >= 0 else text.strip()
    try:
        d, _ = json.JSONDecoder().raw_decode(q)
        d["parts"], d["classes"]
        return d
    except (ValueError, KeyError, TypeError):
        raise FlameError("That is not the line the Studio script printed.", "invalid-json", fix="Run the script of `flame game --snippet` in Studio's command bar and save the line that starts with FLAME-GAME into a file.") from None


# --- what it means -----------------------------------------------------------------------------------------------------
def _vivid(h: str) -> float:
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return (max(r, g, b) - min(r, g, b)) / 255


def judge(raw: dict, style: str | None = None) -> dict:
    """The facts a module needs, out of the numbers. `style` = what the person or the agent says it is; that counts more than any guess."""
    parts = [(*k.split("|"), n, a, f) for k, n, a, f in raw.get("parts", []) if k.count("|") == 3]
    area = sum(p[5] for p in parts) or 1
    share = lambda test: sum(p[5] for p in parts if test(p)) / area
    mats, cols, classes = Counter(), Counter(), Counter(raw.get("classes", {}) or {})
    for c, m, h, _, n, a, f in parts:
        mats[m] += a
        cols[h.upper()] += math.sqrt(a)
    count = sum(p[4] for p in parts) or 1
    meshes = sum(p[4] for p in parts if p[0] in ("MeshPart", "UnionOperation")) / count
    studs = sum(p[4] for p in parts if p[3] == "1") / count
    plain = share(lambda p: p[1] in ("Plastic", "SmoothPlastic", "Neon"))
    skins = classes.get("SurfaceAppearance", 0)
    why, guess = [], "anime"
    if parts:
        if studs > 0.12 or share(lambda p: p[1] == "Plastic") > 0.5 and meshes < 0.15:
            guess, why = "voxel", [f"{studs:.0%} of its parts have studs", f"{share(lambda p: p[1] == 'Plastic'):.0%} is plain plastic"]
        elif skins >= 5 or plain < 0.45:
            guess, why = "realistic", [f"{1 - plain:.0%} of its surface has a real material"] + ([f"{skins} surfaces have their own textures"] if skins else [])
        elif meshes > 0.2 or plain > 0.8:
            guess, why = "lowpoly", [f"{meshes:.0%} of its parts are meshes", f"{plain:.0%} is smooth, plain colour"]
    floor = max((p for p in parts if p[6] > 0), key=lambda p: p[6], default=None)
    light = raw.get("lighting") or {}
    names = lambda q: [n for n, _ in Counter(re.sub(r"(?<=\w)[ _-]?\d+$", "", x) for x in q if isinstance(x, str)).most_common(12)]  # Base1 to Base8 are one thing
    out = {"style": style or guess, "guessed": not style, "why": why, "ground": {"color": floor[2].upper(), "material": floor[1]} if floor else None, "materials": [m for m, _ in mats.most_common(5)], "colors": [c for c, _ in cols.most_common(8)],
           "accents": [c for c, _ in cols.most_common(60) if _vivid(c) > 0.45][:4], "clock": round(float(light["ClockTime"]), 1) if "ClockTime" in light else None, "ambient": light.get("OutdoorAmbient") or light.get("Ambient"),
           "characters": names(raw.get("humanoids", [])), "models": names(raw.get("models", [])), "effects": sum(classes.get(c, 0) for c in ("ParticleEmitter", "Beam", "Trail")), "parts": int(sum(p[4] for p in parts))}
    return {k: v for k, v in out.items() if v not in (None, [], "")}


def known(root) -> dict | None:
    """What is known about the buyer's game in this project, or None."""
    f = Path(root) / "flame.json"
    try:
        g = read_json(f).get("game") if f.is_file() else None
    except FlameError:
        return None
    return g if isinstance(g, dict) and g.get("style") in STYLES else None


def keep(root, facts: dict | None) -> None:
    f = Path(root) / "flame.json"
    d = read_json(f)
    d.pop("game", None)
    write_json(f, {**d, **({"game": facts} if facts else {})})


def told(g: dict) -> list[str]:
    """The same for a reader: what their game is like and what follows from it."""
    s = STYLES[g["style"]]
    out = [f"Their game is {g['style']}" + (" (a guess: " + "; ".join(g.get("why", [])) + ". Look at a screenshot; if it is wrong: flame game --style ...)" if g.get("guessed") and g.get("why") else "") + f": {s['about']}."]
    if g.get("ground"):
        out.append(f"  ground     {g['ground']['color']} {g['ground']['material']}: dust, stones and cracks take this colour by themselves")
    if g.get("colors"):
        out.append("  colours    " + ", ".join(g["colors"][:6]) + ("; bright ones " + ", ".join(g["accents"]) if g.get("accents") else ""))
    if g.get("materials"):
        out.append("  materials  " + ", ".join(g["materials"]))
    if g.get("clock") is not None:
        out.append(f"  light      {g['clock']:g} o'clock" + (": judge the effect by day, a glow that is fine at night is weak here" if 6.5 < g["clock"] < 17.5 else ": dark, the effect's own light carries it"))
    if g.get("characters"):
        out.append("  people     " + ", ".join(g["characters"][:8]) + ": THEIRS. Use them; Flame's own people are only stand-ins for the preview")
    if g.get("models"):
        out.append("  models     " + ", ".join(g["models"][:10]) + ": use these, never remake a thing they already have" + (f' (in the film: s.theirs("{g["models"][0]}", place), and s.their_map(around="{g["models"][0]}", at=place) for what stands round it)' if g.get("map") else ""))
    return out


# --- the brush ---------------------------------------------------------------------------------------------------------
def soften(prelude: str, soft: float) -> str:
    """Flame's paintings cut their tones with hard edges. For a realistic game the same painting runs softly from one tone into the next."""
    return prelude.replace("float w=max(fwidth(x)*.8,1e-4);", f"float w=max(fwidth(x)*.8,{float(soft):.4f});")


def finish(im, brush: dict, cells: int = 1):
    """The last touch on a finished picture in another style: big square pixels, or flat facets. `cells` = how many of these pictures stand side by side in one sheet: the grid is per picture."""
    import numpy as np
    from PIL import Image
    n = int(brush.get("pixels", 0) or brush.get("facets", 0)) * cells
    if not n or n >= im.width:
        return im
    a = np.asarray(im.convert("RGBA"), np.float32)
    a = np.concatenate([a[..., :3] * a[..., 3:] / 255, a[..., 3:]], -1)
    H, W = a.shape[:2]
    if brush.get("pixels"):
        small = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((n, n), Image.BOX), np.float32)
        most = np.percentile(small[..., 3], 99.5)  # a square is there or it is not, as in a pixel drawing: half clear ones look like a blurred picture. What is thin all over, such as mist, stays thin
        small[..., 3] = np.where(small[..., 3] > 0.40 * most, max(51.0, float(np.round(most / 51) * 51)), 0.0) if most > 6 else 0.0
        i, j = np.arange(H) * n // H, np.arange(W) * n // W
        out = small[i][:, j]
        full = np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((n, n), Image.BOX), np.float32)[i][:, j]
        out[..., :3] = full[..., :3] * out[..., 3:] / np.maximum(full[..., 3:], 1)
    else:  # triangles on a shaken grid, each in the one colour of its middle
        r = np.random.default_rng(5)
        X, Y = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        inside = (X > 0) & (X < n) & (Y > 0) & (Y < n)
        P = np.stack([X, Y], -1) + r.uniform(-0.32, 0.32, (n + 1, n + 1, 2)) * inside[..., None]
        P = P / n * (W, H)
        from PIL import ImageDraw
        soft = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA").resize((n * 2, n * 2), Image.BOX)
        s = np.asarray(soft, np.float32)
        page = Image.new("RGBA", (W, H))
        d = ImageDraw.Draw(page)
        for y in range(n):
            for x in range(n):
                A, B, C, D = P[y, x], P[y, x + 1], P[y + 1, x + 1], P[y + 1, x]
                for t in ((A, B, C), (A, C, D)) if (x + y) % 2 else ((A, B, D), (B, C, D)):
                    m = (t[0] + t[1] + t[2]) / 3
                    c = s[min(2 * n - 1, int(m[1] / H * 2 * n)), min(2 * n - 1, int(m[0] / W * 2 * n))]
                    if c[3] > 6:
                        d.polygon([tuple(q) for q in t], fill=tuple(int(v) for v in c))
        out = np.asarray(page, np.float32)
    rgb = np.where(out[..., 3:] > 0, out[..., :3] * 255 / np.maximum(out[..., 3:], 1), 0)
    return Image.fromarray(np.clip(np.concatenate([rgb, out[..., 3:]], -1), 0, 255).astype(np.uint8), "RGBA")


# --- bodies ------------------------------------------------------------------------------------------------------------
def cubes(P, T, D, cell: float):
    """A mesh built again out of cubes of one size: (points, normals, data, triangles). `D` = numbers per corner of each triangle (triangles, 3, k), such as places in a texture or colours: every cube has one of each,
    so it has one colour. Works for closed bodies and for sheets."""
    import numpy as np
    from scipy.ndimage import binary_fill_holes
    A = P[T]
    side = np.maximum(np.linalg.norm(A[:, 1] - A[:, 0], axis=1), np.maximum(np.linalg.norm(A[:, 2] - A[:, 0], axis=1), np.linalg.norm(A[:, 2] - A[:, 1], axis=1)))
    many = np.clip(np.ceil(side / cell * 1.8).astype(int), 1, 60)
    pts, dat = [], []
    for n in np.unique(many):  # points all over every triangle, close enough that no cube is missed
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
        k = i + j <= n
        w = np.stack([i[k], j[k], n - i[k] - j[k]], 1) / n
        m = many == n
        pts.append(np.einsum("wc,tcx->twx", w, A[m]).reshape(-1, 3))
        dat.append(np.einsum("wc,tcx->twx", w, D[m]).reshape(-1, D.shape[2]))
    Q, W = np.concatenate(pts), np.concatenate(dat)
    low = np.floor(Q.min(0) / cell - 1e-6).astype(int) - 1
    I = np.floor(Q / cell + 1e-6).astype(int) - low
    dim = I.max(0) + 2
    key = np.ravel_multi_index(I.T, dim)
    far = np.linalg.norm(Q / cell - low - I - 0.5, axis=1)
    order = np.lexsort((far, key))
    first = np.r_[True, np.diff(key[order]) != 0]
    pick = order[first]
    grid = np.zeros(dim, bool)
    grid[tuple(I[pick].T)] = True
    own = np.full(dim, -1, np.int64)
    own[tuple(I[pick].T)] = pick
    full = binary_fill_holes(grid)
    V, N, C, F = [], [], [], []
    n0 = 0
    for ax in range(3):
        for sg in (1, -1):
            out = grid & ~np.roll(full, -sg, ax)
            at = np.argwhere(out)
            if not len(at):
                continue
            u, v = (ax + 1) % 3, (ax + 2) % 3
            base = np.repeat(at[:, None].astype(float), 4, 1)
            base[:, :, ax] += sg > 0
            for q, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)) if sg > 0 else ((0, 0), (0, 1), (1, 1), (1, 0))):
                base[:, q, u] += a
                base[:, q, v] += b
            nrm = np.zeros(3)
            nrm[ax] = sg
            V.append(((base + low) * cell).reshape(-1, 3))
            N.append(np.tile(nrm, (4 * len(at), 1)))
            C.append(np.repeat(W[own[tuple(at.T)]], 4, 0))
            f = n0 + 4 * np.arange(len(at))[:, None]
            F.append(np.concatenate([f + (0, 1, 2), f + (0, 2, 3)]))
            n0 += 4 * len(at)
    return np.concatenate(V), np.concatenate(N), np.concatenate(C), np.concatenate(F)


def cube(size: float) -> float:
    """How big the cubes of a liquid are, in studs: about one, a little finer in a small splash."""
    return max(size / 42, min(1.0, size / 18))


def flats(P, T, D, cell: float):
    """The same mesh with few, large, flat triangles, each in one colour."""
    import numpy as np
    from scipy.spatial import cKDTree
    _, ix = np.unique(np.floor(P / cell).astype(np.int64), axis=0, return_inverse=True)
    ix = ix.ravel()
    k = np.bincount(ix)
    M = np.stack([np.bincount(ix, P[:, i]) for i in range(3)], 1) / k[:, None]
    t = ix[T]
    good = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
    t = t[good]
    if len(t) < 4:
        t, M, good = T, P, np.ones(len(T), bool)
    _, keep = np.unique(np.sort(t, 1), axis=0, return_index=True)
    t = t[np.sort(keep)]
    A = M[t]
    f = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    f /= np.maximum(np.linalg.norm(f, axis=1, keepdims=True), 1e-9)
    _, near = cKDTree(P[T].mean(1)).query(A.mean(1))
    return A.reshape(-1, 3), np.repeat(f, 3, 0), np.repeat(D[near].mean(1), 3, 0), np.arange(3 * len(t)).reshape(-1, 3)


def _piece(P, T) -> float:
    """How long the usual loose piece of a mesh is."""
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, ix = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    t = ix.ravel()[T]
    n = int(t.max()) + 1
    _, c = connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), directed=False)
    own = c[ix.ravel()]
    lo, hi = np.full((c.max() + 1, 3), np.inf), np.full((c.max() + 1, 3), -np.inf)
    np.minimum.at(lo, own, P)
    np.maximum.at(hi, own, P)
    long = (hi - lo).max(1)
    long = long[np.isfinite(long) & (long > 0)]
    return float(np.median(long)) if len(long) else 1.0


def rebuilt(m: dict, body: dict) -> dict:
    """A finished mesh in the style of their game: of cubes, or of a few large facets. Sockets, part names and materials stay."""
    import numpy as np

    from .glb import weld
    how, n = (cubes, body["cubes"]) if body.get("cubes") else (flats, body["facets"])
    whole = [q for q in m["parts"].values() if q["vertices"]]
    lo, hi = np.min([q["min"] for q in whole], 0), np.max([q["max"] for q in whole], 0)
    _, mid, long = sorted(float(v) for v in hi - lo)
    cell = max(long / (2.3 * n), mid / (0.55 * n), 1e-4)  # as fine as its thickness needs, whatever its length
    parts = {}
    for name, q in m["parts"].items():
        if not q["vertices"]:
            parts[name] = q
            continue
        P, C, pair, S = np.array(q["vertices"], float), np.array(q["corners"], float), np.array(q["triangles"], int), np.array(q["slots"], int)
        T, D = pair[:, :, 0], np.concatenate([C[pair[:, :, 1]][:, :, 3:5], np.repeat(S[:, None, None], 3, 1), *([np.array(q["colors"], float)[pair[:, :, 0]]] if q.get("colors") else [])], 2)
        piece = _piece(P, T)  # a row of teeth is many small things, not one long one
        own = min(cell, max(piece / 4, cell / 5)) if body.get("cubes") else cell if piece > 5 * cell else 1e-4
        while True:
            V, N, W, F = how(P, T, D, own)
            if len(F) <= 9000 or own < 2e-4:
                break
            own *= 1.25
        w = weld(np.round(V, 5).tolist(), np.hstack([N, W[:, :2]]).round(5).tolist(), F.tolist(), np.round(W[F[:, 0], 2]).astype(int).tolist())
        if q.get("colors"):
            from scipy.spatial import cKDTree
            _, i = cKDTree(V).query(np.array(w["vertices"], float))
            w["colors"] = np.round(W[i, 3:6], 3).tolist()
        parts[name] = {**{k: v for k, v in q.items() if k not in w and k != "colors"}, **w, "color": q.get("color")}
    return {**m, "parts": parts}
