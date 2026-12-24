"""Get the programs Flame works with. Someone who just bought Flame should never have to install anything by hand.

Blender is a separate program under its own licence: Flame downloads the official build from blender.org, checks it against
the checksum published beside it, and keeps it in Flame's own folder. Nothing is installed for the whole machine, no
administrator rights are needed, and deleting the folder removes it. FLAME_NO_DOWNLOAD=1 turns all of this off.
"""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from .core import FlameError

BLENDER = "5.3.1"
SITE = "https://download.blender.org/release"
NEEDS_MB = 2600  # the packed and the unpacked copy together, for a moment


def folder() -> Path:
    """Flame's own tools folder: beside the Python environment Flame runs in, or wherever FLAME_TOOLS says."""
    return Path(os.environ.get("FLAME_TOOLS") or Path(sys.prefix) / "flame-tools")


def allowed() -> bool:
    return os.environ.get("FLAME_NO_DOWNLOAD", "") in ("", "0")


def build_name(system: str | None = None, machine: str | None = None) -> str | None:
    """The official build for this machine, or None when blender.org has none."""
    s, m = system or sys.platform, (machine or platform.machine()).lower()
    arm = m in ("arm64", "aarch64")
    kind = {"linux": None if arm else "linux-x64.tar.xz", "win32": "windows-arm64.zip" if arm else "windows-x64.zip", "darwin": "macos-arm64.dmg" if arm else None}.get(s)
    return kind and f"blender-{BLENDER}-{kind}"


def _exe(root: Path) -> Path | None:
    for pattern in ("blender", "blender.exe", "*/blender", "*/blender.exe", "Blender.app/Contents/MacOS/Blender", "*/Blender.app/Contents/MacOS/Blender"):
        for f in sorted(root.glob(pattern), reverse=True):
            if f.is_file():
                return f
    return None


def own_blender() -> Path | None:
    return _exe(folder() / f"blender-{BLENDER}")


def usual_places(name: str) -> list[Path]:
    """Where installers put a program without telling the command line about it, newest first."""
    if name == "blender":
        found = [p for base in {os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramW6432", r"C:\Program Files")} for p in Path(base).glob("Blender Foundation/Blender */blender.exe")] if os.name == "nt" else [Path("/Applications/Blender.app/Contents/MacOS/Blender")] if sys.platform == "darwin" else []
        number = lambda p: [int(x) for x in p.parent.name.split()[-1].split(".") if x.isdigit()]
        return sorted((p for p in found if p.is_file()), key=number if os.name == "nt" else str, reverse=True)
    if name == "ffmpeg":  # a normal Python package that carries the program
        try:
            import imageio_ffmpeg
            return [Path(imageio_ffmpeg.get_ffmpeg_exe())]
        except (ImportError, RuntimeError, OSError):
            return []
    return []


def _open(url: str, to: Path, tell=None) -> None:
    """Download to a file. Python's own downloader first; curl (part of Windows, macOS and most Linux systems) when that cannot connect."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Python"}), timeout=60) as r, open(to, "wb") as f:
            total, got, said = int(r.headers.get("Content-Length") or 0), 0, 0
            while block := r.read(1 << 20):
                f.write(block)
                got += len(block)
                if tell and total and got * 10 // total > said:
                    said = got * 10 // total
                    tell(f"  {said * 10} %  ({got >> 20} of {total >> 20} MB)")
            if total and got != total:
                raise OSError(f"the download stopped at {got} of {total} bytes")
        return
    except (urllib.error.URLError, OSError) as e:
        why = e
    curl = shutil.which("curl") if url.startswith("https://") else None
    if not curl or subprocess.run([curl, "-fsSL", "--retry", "2", "-o", str(to), url]).returncode:
        raise FlameError(f"Could not download {url}: {why}", "download-failed", fix="Check the internet connection and run flame setup again, or install Blender from blender.org yourself; Flame finds it.", status="unsupported") from None


def _sha(f: Path) -> str:
    h = hashlib.sha256()
    with open(f, "rb") as q:
        while block := q.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def _unpack(pack: Path, to: Path) -> None:
    if pack.name.endswith(".zip"):
        with zipfile.ZipFile(pack) as z:
            z.extractall(to)
    elif pack.name.endswith(".dmg"):
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", t, str(pack)], check=True, stdout=subprocess.DEVNULL)
            try:
                shutil.copytree(Path(t) / "Blender.app", to / "Blender.app", symlinks=True)
            finally:
                subprocess.run(["hdiutil", "detach", t], stdout=subprocess.DEVNULL)
    else:
        with tarfile.open(pack) as z:
            z.extractall(to, filter="data")


def blender(tell=lambda *_: None) -> Path:
    """The official Blender in Flame's own folder, downloaded the first time."""
    if exe := own_blender():
        return exe
    name = build_name()
    if not name:
        raise FlameError(f"blender.org has no build for this machine ({sys.platform}, {platform.machine()}).", "missing-tool", fix="Install Blender 5 another way and set FLAME_BLENDER to it.", status="unsupported")
    home = folder()
    try:
        home.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix=".getting-", dir=home))
    except OSError as e:
        raise FlameError(f"Flame cannot write to its tools folder: {e}", "tools-folder", str(home), "Set FLAME_TOOLS to a folder you can write to.", status="unsupported") from None
    try:
        if (free := shutil.disk_usage(home).free >> 20) < NEEDS_MB:
            raise FlameError(f"Blender needs about {NEEDS_MB / 1000:.1f} GB free while it unpacks; there is {free / 1000:.1f} GB.", "disk-full", str(home), "Free some space, or set FLAME_TOOLS to a folder on another disk.", status="unsupported")
        site = f"{(os.environ.get('FLAME_BLENDER_SITE') or SITE).rstrip('/')}/Blender{BLENDER.rsplit('.', 1)[0]}"
        tell(f"Getting Blender {BLENDER} from {site.split('/')[2] or 'a local copy'} (one time only)")
        _open(f"{site}/blender-{BLENDER}.sha256", work / "sums")
        want = next((x.split()[0].lower() for x in (work / "sums").read_text().splitlines() if x.split()[1:] and x.split()[1].lstrip("*") == name), None)
        if not want:
            raise FlameError(f"The published checksums do not list {name}.", "download-failed", site, "Install Blender 5 from blender.org yourself; Flame finds it.", status="unsupported")
        _open(f"{site}/{name}", work / name, tell)
        if (got := _sha(work / name)) != want:
            raise FlameError("The Blender download does not match its published checksum, so it was thrown away.", "download-failed", f"{got} instead of {want}", "Run flame setup again.", status="unsupported")
        tell("  unpacking")
        _unpack(work / name, work / "app")
        if not _exe(work / "app"):
            raise FlameError("The Blender download did not contain Blender.", "download-failed", site, status="unsupported")
        try:
            (work / "app").replace(home / f"blender-{BLENDER}")
        except OSError:  # another Flame finished first
            if not own_blender():
                raise
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return own_blender()
