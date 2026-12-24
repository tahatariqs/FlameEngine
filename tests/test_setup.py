"""Flame gets its own missing programs. The Blender site is played by a local folder, so nothing is downloaded here."""
import hashlib
import io
import sys
import tarfile

import pytest

from flame import fetch, tools
from flame.core import FlameError

linux = pytest.mark.skipif(sys.platform != "linux", reason="packs a Linux build")


@pytest.fixture
def site(tmp_path, monkeypatch):
    d = tmp_path / "site" / f"Blender{fetch.BLENDER.rsplit('.', 1)[0]}"
    d.mkdir(parents=True)
    name = fetch.build_name("linux", "x86_64")
    with tarfile.open(d / name, "w:xz") as z:
        text = f"#!/bin/sh\necho Blender {fetch.BLENDER}\n".encode()
        q = tarfile.TarInfo(name.removesuffix(".tar.xz") + "/blender")
        q.size, q.mode = len(text), 0o755
        z.addfile(q, io.BytesIO(text))
    (d / f"blender-{fetch.BLENDER}.sha256").write_text(f"{'0' * 64}  blender-{fetch.BLENDER}-windows-x64.zip\n{hashlib.sha256((d / name).read_bytes()).hexdigest()}  {name}\n")
    monkeypatch.setenv("FLAME_BLENDER_SITE", (tmp_path / "site").as_uri())
    monkeypatch.setenv("FLAME_TOOLS", str(tmp_path / "tools"))
    monkeypatch.setenv("PATH", "/nowhere")
    monkeypatch.delenv("FLAME_BLENDER", raising=False)
    monkeypatch.delenv("FLAME_NO_DOWNLOAD", raising=False)
    monkeypatch.setattr(fetch.platform, "machine", lambda: "x86_64")
    monkeypatch.setattr(fetch, "NEEDS_MB", 1)
    return d


@linux
def test_a_missing_blender_is_fetched_checked_and_found_again(site, tmp_path):
    assert tools.find("blender") is None
    exe = tools.need("blender")
    assert exe.is_relative_to(tmp_path / "tools") and tools.find("blender") == exe
    assert fetch.BLENDER in tools.version("blender")
    assert [p.name for p in (tmp_path / "tools").iterdir()] == [f"blender-{fetch.BLENDER}"]  # no leftovers
    (site / fetch.build_name("linux", "x86_64")).unlink()
    assert tools.need("blender") == exe  # nothing is downloaded twice


@linux
def test_an_old_blender_on_the_machine_is_replaced(site, tmp_path, monkeypatch):
    old = tmp_path / "bin" / "blender"
    old.parent.mkdir()
    old.write_text("#!/bin/sh\necho Blender 4.0.2\n")
    old.chmod(0o755)
    monkeypatch.setenv("PATH", str(old.parent))
    assert tools.find("blender") == old
    assert tools.need("blender").is_relative_to(tmp_path / "tools")


@linux
def test_a_damaged_download_is_never_installed(site, tmp_path):
    f = site / fetch.build_name("linux", "x86_64")
    f.write_bytes(f.read_bytes() + b"x")
    with pytest.raises(FlameError, match="checksum"):
        tools.need("blender")
    assert not any((tmp_path / "tools").iterdir())


def test_downloads_can_be_turned_off_and_a_chosen_blender_is_respected(site, monkeypatch):
    monkeypatch.setenv("FLAME_NO_DOWNLOAD", "1")
    with pytest.raises(FlameError) as e:
        tools.need("blender")
    assert "flame setup" in e.value.diagnostics[0].fix
    monkeypatch.delenv("FLAME_NO_DOWNLOAD")
    monkeypatch.setenv("FLAME_BLENDER", "/nowhere/blender")
    with pytest.raises(FlameError):
        tools.need("blender")


def test_every_common_machine_has_a_build():
    assert all(fetch.build_name(*q) for q in (("win32", "AMD64"), ("win32", "ARM64"), ("darwin", "arm64"), ("linux", "x86_64")))
    assert fetch.build_name("linux", "aarch64") is None


def test_ffmpeg_comes_with_flame(monkeypatch):
    pytest.importorskip("imageio_ffmpeg")
    monkeypatch.setenv("PATH", "/nowhere")
    monkeypatch.delenv("FLAME_FFMPEG", raising=False)
    assert "ffmpeg" in tools.version("ffmpeg")
