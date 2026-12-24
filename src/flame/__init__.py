"""Flame Engine desktop toolkit."""
from pathlib import Path

__version__ = "0.1.0"
RUNTIME_VERSION = "0.1.0"
SCHEMA_VERSION = 2

_HERE = Path(__file__).resolve().parent


def resource(*parts: str) -> Path:
    """Find a file shipped beside the package, in a checkout or in an installed wheel."""
    for root in (_HERE.parents[1], _HERE / "_bundled"):
        p = root.joinpath(*parts)
        if p.exists():
            return p
    raise FileNotFoundError("Flame resource is missing: " + "/".join(parts))
