"""Fog, light and smoke that stand in a whole place, set up in Studio with tags instead of code: `flame air` packs `VFX/Air.luau` with its pictures, a script that starts it and a small room to look at."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .core import write_bytes

ID = "flame-air"
KINDS = ("tire", "exhaust", "plume", "fire", "soot", "dust", "rocket")
SCENE = '''"""The clouds, beams and pictures that `flame air` packs. Change colours or thickness here, then run `flame air` again."""
from flame.kit import Scene

s = Scene("flame-air", "Volumetric air", 6, world="city-day", prompt="volumetric fog, light and smoke for a whole place")
s.street("night")
s.point("lamp", (0, 9, -20))
name = lambda new: s.layers[-1].update(id=new)
s.fog(0, 6, (0, 0, -20), area=(80, 12, 80), lamps=[s.lamp("lamp")])
name("fog")
for i, kind in enumerate(("tire", "exhaust", "plume", "fire", "soot", "dust", "rocket")):
    s.smoke(0, 5, (-24 + 8 * i, 1, -30), kind)
    name(kind)
s.light_beam(0, 6, "lamp", (0, -0.4, -1))
s.god_rays(0, 6, (0, 0, -40), count=2)
for old, new in (("beam-of-light", "cone"), ("light-beam", "beam"), ("god-ray", "shaft-1"), ("god-ray-2", "shaft-2")):   # the names FlameAir asks for
    next(l for l in s.layers if l["id"] == old)["id"] = new
s.shot(0, (14, 5, 6), (0, 5, -24), 60)
s.shot(6, (10, 5, 4), (0, 5, -24), 60, 0, "linear")
s.save()
'''
CLIENT = '''-- Starts Flame's volumetric air on this player's screen. Tags and attributes do the rest; see README.md.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Flame = require(ReplicatedStorage:WaitForChild("Flame"))
local Effects = ReplicatedStorage:WaitForChild("FlameEffects")
local Art = ReplicatedStorage:FindFirstChild("FlameLocalArt")
if Art and game:GetService("RunService"):IsStudio() then -- in Studio the pictures show before they are uploaded
	require(ReplicatedStorage.Flame.Dev).LocalArt(Flame, Art)
end
local Air = require(ReplicatedStorage.Flame.VFX.Air)
Air.Start(Flame, require(Effects:WaitForChild("flame-air")), {
	budget = 320, -- pieces of cloud on screen at the highest graphics level; fewer is faster
	distance = 260, -- studs; what is farther away rests
})
'''
README = """# Flame volumetric air

Fog with a body, lamps whose light stands in the air, sun that falls through windows, and smoke. All of it is set up in Studio with **tags** and **attributes**, no code.

## Put it into your game
1. Open `{name}.rbxl` and press Play: a small street with every kind in it.
2. Copy `Flame`, `FlameEffects`{local} from its ReplicatedStorage into yours, and `FlameAir` from its StarterPlayerScripts into yours.
3. Tag things (Properties > Tags):

| Tag | On what | Attributes you may add |
|---|---|---|
| `FlameFog` | a part; fog fills its box. Make it invisible, CanCollide and CanQuery off | `Density` 0 to 1 (0.24), `Color`, `Drift` (Vector3, studs a second), `Follow` (true: the box stays round the player) |
| `FlameLight` | a SpotLight, SurfaceLight or PointLight | `Air` 0 to 1: how much of the beam is seen in clear air (0.5), `Power` (1), `Reach` (1.4 times its Range) |
| `FlameShafts` | a part as large and thin as the window or the hole in the roof | `Power` (1), `Count` (5), `Reach` (90), `Color` |
| `FlameSmoke` | a part or an attachment | `Kind`: {kinds}. `On` (true or false, change it while the game runs), `Size`, `Density`, `Color` |

Fog and smoke light up by themselves in every `FlameLight` that reaches them: headlights in tyre smoke, a police light in fog. A wall cuts a beam off. Lamps may move, blink and change colour.

A car: `FlameLight` on its headlights, two attachments with `FlameSmoke` and `Kind = "tire"` at its rear wheels, and your own script sets `On` while they slip:

```lua
attachment:SetAttribute("On", slip > 0.3)
```

It only draws on the player's own screen and has a budget: the nearest things go first, weak devices get fewer and larger pieces. Change `budget` and `distance` in `FlameAir`.

## Pictures
{pictures}

Checked so far: against Flame's simulated Roblox, not yet inside Roblox Studio.
"""


def room() -> dict:
    """A piece of a street at night for the place file: a lamp in fog, a car's lights, a vent, a hall whose window lets the sun in."""
    part = lambda at, size, color=(0.24, 0.25, 0.27), material="Concrete", **k: {"$className": "Part", "$properties": {"Anchored": True, "Position": list(at), "Size": list(size), "Color": list(color), "Material": material, **k.pop("props", {})}, **k}
    ghost = {"Transparency": 1, "CanCollide": False, "CanQuery": False, "CanTouch": False, "CastShadow": False}
    tag = lambda *names: {"Tags": list(names)}
    spot = lambda **p: {"$className": "SpotLight", "$properties": {"Range": 48, "Brightness": 2, "Angle": 44, "Shadows": True, **tag("FlameLight"), **p}}
    return {"Street": {"$className": "Model",
                       "Road": part((0, -0.5, 0), (220, 1, 220), (0.13, 0.13, 0.14), "Asphalt"),
                       "Fog": part((0, 6, -30), (130, 12, 110), props={**ghost, **tag("FlameFog")}),
                       "Post": part((-16, 9, -34), (0.6, 18, 0.6), (0.1, 0.1, 0.1), "Metal"),
                       "Lamp": part((-13, 18, -34), (3, 0.4, 1.4), (1, 0.9, 0.7), "Neon", Light=spot(Face="Bottom", Color=[1, 0.82, 0.55], Angle=70, Range=30)),
                       "Car": part((9, 2.2, -26), (6, 2.6, 13), (0.45, 0.06, 0.05), "Metal"),
                       **{f"Headlight{n}": part((9 + x, 2.3, -32.6), (1.2, 0.6, 0.2), (1, 1, 0.92), "Neon", Light=spot(Face="Front", Color=[1, 0.96, 0.86], Attributes={"Air": {"Float64": 0.7}})) for n, x in (("L", -2.1), ("R", 2.1))},
                       **{f"Tyre{n}": part((9 + x, 0.8, -21), (0.4, 0.4, 0.4), props={**ghost, **tag("FlameSmoke"), "Attributes": {"Kind": {"String": "tire"}}}) for n, x in (("L", -2.4), ("R", 2.4))},
                       "Vent": part((-6, 0.05, -20), (4, 0.1, 2), (0.08, 0.08, 0.08), "DiamondPlate", props={**tag("FlameSmoke"), "Attributes": {"Kind": {"String": "plume"}, "Density": {"Float64": 0.3}, "Color": {"Color3": [0.86, 0.88, 0.9]}}})}}


def pack(project, build, out: Path, dev: bool) -> dict:
    """The package of `flame export` for the pictures and clouds, with the starter script and the room added."""
    from . import delivery
    d = delivery.export(project, [build], out, dev)
    shutil.rmtree(out / "usage", ignore_errors=True)
    write_bytes(out / "FlameAir.client.luau", CLIENT.encode())
    f = out / "default.project.json"
    tree = json.loads(f.read_text("utf-8"))
    tree["tree"] |= {"StarterPlayer": {"StarterPlayerScripts": {"FlameAir": {"$path": "FlameAir.client.luau"}}}, "Workspace": room(),
                     "Lighting": {"$properties": {"ClockTime": 21, "Brightness": 1.2, "Ambient": [0.09, 0.1, 0.13], "OutdoorAmbient": [0.12, 0.13, 0.17]}}}
    write_bytes(f, (json.dumps(tree, indent=2) + "\n").encode())
    wait = delivery.waiting(build)
    pictures = (f"{len(wait)} pictures are not uploaded yet, so a published game shows plain stand-ins. In Studio they show from the folder FlameLocalArt." if dev else f"{len(wait)} pictures are not uploaded yet, so the clouds look plain. For a look in Studio without any upload: `flame air --dev`.") + " Uploading them: `flame assets upload flame-air --owner user:<id>`, then `flame air` again." if wait else "All pictures have their Roblox IDs."
    write_bytes(out / "README.md", README.format(name=out.name, local=", `FlameLocalArt`" if dev else "", kinds=", ".join(f"`{k}`" for k in KINDS), pictures=pictures).encode())
    d["rojo"] = delivery.rojo_build(f, out / f"{out.name}.rbxl")
    d["waiting"] = wait
    return d


__all__ = ["ID", "KINDS", "SCENE", "pack", "room"]
