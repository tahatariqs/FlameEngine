"""Flame Motion: character animation from a coding agent. Moves are written as a script, posed, checked, drawn and packed for Roblox."""
from pathlib import Path

__version__ = "0.1.0"


def guide() -> Path:
    """The instructions for the agent: a folder with SKILL.md in it."""
    here = Path(__file__).resolve().parent
    for p in (here.parents[1] / ".claude" / "skills" / "flame-motion", here / "data" / "guide"):
        if (p / "SKILL.md").is_file():
            return p
    raise FileNotFoundError("The Flame Motion guide is missing from this install.")


def examples() -> Path:
    """Finished moves to read: <name>/move.py."""
    here = Path(__file__).resolve().parent
    return next((p for p in (here.parents[1] / "examples" / "showcase" / "moves", here / "data" / "examples") if p.is_dir()), here / "data" / "examples")


def __getattr__(name):
    if name == "Move":
        from .kit import Move
        return Move
    if name == "Fight":
        from .fight import Fight
        return Fight
    raise AttributeError(name)
