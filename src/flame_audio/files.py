"""Reading and writing sound files. WAV is handled here; every other format goes through ffmpeg."""
from __future__ import annotations

import json
import re
import struct
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

from .core import Problem
from .synth import RATE

FORMATS = (".wav", ".ogg", ".mp3", ".flac", ".m4a", ".aac", ".opus", ".aif", ".aiff", ".wma", ".mp4", ".mov", ".webm", ".mkv")


@lru_cache(1)
def ffmpeg() -> str:
    import os
    import shutil
    if p := os.environ.get("FLAME_FFMPEG"):
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        if p := shutil.which("ffmpeg"):
            return p
    raise Problem("ffmpeg is missing; Flame Audio needs it for films and for every format but WAV.", "no-ffmpeg", fix="Run flame setup, or pip install imageio-ffmpeg")


def write_wav(path: Path, x: np.ndarray, rate: int = RATE, bits: int = 24) -> Path:
    x = np.clip(np.nan_to_num(np.asarray(x, float)), -1, 1)
    ch = 1 if x.ndim == 1 else x.shape[1]
    if bits == 16:
        rng = np.random.default_rng(0)
        d = (rng.random(x.shape) - rng.random(x.shape))  # a whisper of noise instead of rounding grit
        raw = np.clip(np.round(x * 32767 + d * 0.5), -32768, 32767).astype("<i2").tobytes()
    else:
        raw = np.round(x * 8388607).astype("<i4").reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    head = b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, ch, rate, rate * ch * bits // 8, ch * bits // 8, bits) + b"data" + struct.pack("<I", len(raw))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(head + raw)
    tmp.replace(path)
    return path


def about(path: Path) -> dict:
    """What a file holds, from ffmpeg's own words."""
    path = Path(path)
    if not path.is_file():
        raise Problem(f"There is no file {path}.", "no-file", str(path), "Check the path.")
    if not path.stat().st_size:
        raise Problem(f"{path.name} is empty.", "empty-file", str(path), "Export it again from where it came from.")
    t = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace").stderr
    a, v = re.search(r"Audio: (\w+)[^\n]*?, (\d+) Hz, ([\w.() ]+)", t), re.search(r"Video: (\w+)[^\n]*?, (\d+)x(\d+)[^\n]*?([\d.]+) fps", t)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    if not a and not v:
        raise Problem(f"{path.name} is not a sound or film Flame can read.", "unreadable", str(path), "Use WAV, OGG, MP3, FLAC or MP4.")
    out = {"file": str(path), "seconds": round(int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), 3) if d else None, "bytes": path.stat().st_size}
    if a:
        out |= {"codec": a[1], "rate": int(a[2]), "channels": {"mono": 1, "stereo": 2}.get(a[3].strip().split("(")[0], 2 if "." not in a[3] else int(a[3][0]) + int(a[3][2]))}
    if v:
        out |= {"video": v[1], "width": int(v[2]), "height": int(v[3]), "fps": float(v[4])}
    return out


def read(path, mono: bool = False) -> tuple[np.ndarray, dict]:
    """(samples at 48 kHz, what the file was). Mono files stay mono."""
    info = about(Path(path))
    if "codec" not in info:
        raise Problem(f"{Path(path).name} has no sound in it.", "silent-film", str(path), "This needs a file with sound.")
    ch = 1 if mono or info["channels"] == 1 else 2
    r = subprocess.run([ffmpeg(), "-nostdin", "-v", "error", "-i", str(path), "-vn", "-ac", str(ch), "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout[:len(r.stdout) // (4 * ch) * 4 * ch], "<f4").astype(float)
    if not len(x):
        raise Problem(f"{Path(path).name} could not be decoded.", "unreadable", str(path), r.stderr.decode(errors="replace").strip()[:200] or "Try converting it to WAV.")
    x = np.nan_to_num(x)
    return (x if ch == 1 else x.reshape(-1, 2)), info


CODECS = {".ogg": ["-c:a", "libvorbis", "-q:a", "6"], ".mp3": ["-c:a", "libmp3lame", "-b:a", "256k"], ".flac": ["-c:a", "flac"], ".m4a": ["-c:a", "aac", "-b:a", "320k"], ".opus": ["-c:a", "libopus", "-b:a", "160k"]}


def write(path: Path, x: np.ndarray, rate: int = RATE) -> Path:
    """The ending picks the format."""
    path = Path(path)
    if path.suffix == ".wav":
        return write_wav(path, x, rate)
    if path.suffix not in CODECS:
        raise Problem(f"Flame cannot write '{path.suffix}' files.", "format", str(path), "Use .wav, " + ", ".join(CODECS))
    path.parent.mkdir(parents=True, exist_ok=True)
    x = np.clip(np.nan_to_num(np.asarray(x, "<f4")), -1, 1)
    tmp = path.with_name(path.stem + ".part" + path.suffix)
    r = subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", str(1 if x.ndim == 1 else 2), "-i", "-", "-ar", str(rate), *CODECS[path.suffix], "-fflags", "+bitexact", "-flags:a", "+bitexact", str(tmp)], input=x.tobytes(), capture_output=True)
    if r.returncode or not tmp.exists():
        tmp.unlink(missing_ok=True)
        raise Problem(f"Could not write {path.name}.", "encode", str(path), r.stderr.decode(errors="replace").strip()[:200])
    tmp.replace(path)
    return path


def film(video: Path, x: np.ndarray, out: Path, keep: float = 0.0, seconds: float | None = None) -> dict:
    """Puts a sound under a film without touching a single picture. `keep` mixes in the film's own sound at that level."""
    info = about(video)
    if "video" not in info:
        raise Problem(f"{Path(video).name} has no pictures.", "no-video", str(video), "Give a film: .mp4, .mov or .webm.")
    out = Path(out)
    if out.exists() and out.samefile(video):
        raise Problem("That would write over the film itself.", "same-file", str(out), "Give the version with sound a name of its own.")
    out.parent.mkdir(parents=True, exist_ok=True)
    wav, tmp = out.with_suffix(".part.wav"), out.with_suffix(".part.mp4")
    if keep and "codec" in info:
        own = read(video)[0]
        own = own if own.ndim == 2 else np.stack([own, own], 1)
        n = min(len(own), len(x))
        x = x.copy()
        x[:n] += own[:n] * keep
    write_wav(wav, x)
    try:
        r = subprocess.run([ffmpeg(), "-nostdin", "-y", "-v", "error", "-i", str(video), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", *(["-t", str(seconds)] if seconds else []), str(tmp)], capture_output=True)
        if r.returncode or not tmp.exists():
            raise Problem("Could not put the sound on the film.", "encode", str(out), r.stderr.decode(errors="replace").strip()[:300])
        tmp.replace(out)
    finally:
        wav.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
    return about(out)


def frames(video: Path, fps: float, width: int, start: float = 0.0, seconds: float | None = None, numbers: tuple[int, int, int] | None = None) -> np.ndarray:
    """Pictures from a film, count x height x width x 3. `numbers`, (first, last, every), picks them by their place in the film instead."""
    info = about(video)
    if "video" not in info:
        raise Problem(f"{Path(video).name} has no pictures.", "no-video", str(video), "Give a film: .mp4, .mov or .webm.")
    h = max(2, round(info["height"] * width / info["width"] / 2) * 2)
    pick = f"setpts=PTS-0.002/TB,fps={fps}:round=up" if numbers is None else "select='between(n,{0},{1})*not(mod(n-{0},{2}))'".format(*numbers)
    cmd = [ffmpeg(), "-nostdin", "-v", "error", "-ss", str(start), "-i", str(video), *(["-t", str(seconds)] if seconds else []), *(["-fps_mode", "passthrough"] if numbers else []), "-vf", f"{pick},scale={width}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw[:len(raw) // (h * width * 3) * h * width * 3], np.uint8).reshape(-1, h, width, 3)


def sidecar(path: Path) -> dict:
    p = Path(str(path) + ".licence.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
