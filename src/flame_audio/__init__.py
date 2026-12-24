"""Flame Audio: sound design from a coding agent. Sounds are made from nothing, layered, mixed, checked and packed for Roblox."""
__version__ = "0.1.0"
ENGINE = 1  # goes up whenever a change makes old recipes sound different, so cached layers are made again


def library_sources():
    """Every sound source, with the files that hold them loaded."""
    from . import made, nature, recordings, sources  # noqa: F401
    return sources


def __getattr__(name):
    if name == "Sound":
        from .kit import Sound
        return Sound
    raise AttributeError(name)
