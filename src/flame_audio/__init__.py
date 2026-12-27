"""Flame Audio: sound design from a coding agent. Sounds are worked out from what a thing is made of, with real recordings under them, layered, mixed, checked and packed for Roblox."""
from pathlib import Path

__version__ = "0.1.0"
ENGINE = 1  # goes up whenever a change makes old recipes sound different, so cached layers are made again


def library_sources():
    """Every sound source, with the files that hold them loaded."""
    from . import made, mouth, nature, recordings, revs, sources  # noqa: F401
    return sources


def guide() -> Path:
    """The instructions for the agent: a folder with SKILL.md in it."""
    here = Path(__file__).resolve().parent
    for p in (here.parents[1] / ".claude" / "skills" / "flame-audio", here / "data" / "guide"):
        if (p / "SKILL.md").is_file():
            return p
    raise FileNotFoundError("The Flame Audio guide is missing from this install.")


def examples() -> Path:
    """Finished sounds to read: <name>/sound.py."""
    here = Path(__file__).resolve().parent
    return next((p for p in (here.parents[1] / "examples" / "showcase" / "sounds", here / "data" / "examples") if p.is_dir()), here / "data" / "examples")


def __getattr__(name):
    if name == "Sound":
        from .kit import Sound
        return Sound
    raise AttributeError(name)
