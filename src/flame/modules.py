"""The Flame modules installed here. Each is its own package; the base finds them, adds their commands and lets them ask for each other."""
from __future__ import annotations

import importlib
from functools import lru_cache
from importlib import metadata, util

# package: (name, what it is for, the module whose import registers its commands)
KNOWN = {"flame.kit": ("Flame FX", "effects, creatures, water, destruction, cameras and finished films", "flame.cli_fx"),
         "flame_motion": ("Flame Motion", "character animation: fights, walks, emotes and entrances made from a script, checked and packed", "flame_motion.cli"),
         "flame_audio": ("Flame Audio", "sound design: every sound made for the moment, layered, mixed and packed", "flame_audio.cli")}


def guides() -> dict:
    """The instructions of every module installed here: {name of the skill: its folder}."""
    from . import resource
    out = {}
    if has("flame.kit"):
        out["flame"] = resource(".claude", "skills", "flame")
    if has("flame_motion"):
        out["flame-motion"] = importlib.import_module("flame_motion").guide()
    if has("flame_audio"):
        out["flame-audio"] = importlib.import_module("flame_audio").guide()
    return out


def has(package: str) -> bool:
    try:
        return util.find_spec(package) is not None
    except ModuleNotFoundError:
        return False


@lru_cache(1)
def load() -> list[dict]:
    """Imports every module's commands. A module that is broken is reported, never allowed to take the others down."""
    out, extra = [], {}
    for e in metadata.entry_points(group="flame.modules"):  # modules this version has not heard of yet
        if e.value.split(".")[0] not in KNOWN and e.value not in {k[2] for k in KNOWN.values()}:
            extra[e.value.split(":")[0].rsplit(".", 1)[0]] = (e.name, "", e.value)
    for package, (name, about, commands) in {**KNOWN, **extra}.items():
        if not has(package):
            out.append({"name": name, "about": about, "installed": False})
            continue
        row = {"name": name, "about": about, "installed": True}
        try:
            if commands:
                importlib.import_module(commands)
            row["version"] = getattr(importlib.import_module(package.split(".")[0]), "__version__", "")
        except Exception as e:  # noqa: BLE001
            row["problem"] = f"{type(e).__name__}: {str(e)[:200]}"
        out.append(row)
    return out
