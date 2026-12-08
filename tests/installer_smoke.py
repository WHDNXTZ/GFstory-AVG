"""Install the release in an isolated directory, verify all bytes and exercise the packaged executable."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").digest()


def main():
    version = json.loads((ROOT / "package.json").read_bytes())["version"]
    setup = (
        ROOT / "release" / f"GFStory-Frontline-Echoes-{version}-Windows-x64-Setup.exe"
    )
    target = Path(tempfile.mkdtemp(prefix="install-qa-", dir=BUILD)).resolve()
    assert target.parent == BUILD.resolve() and target.name.startswith("install-qa-")
    process = {
        "check": True,
        "timeout": 240,
        "creationflags": subprocess.CREATE_NO_WINDOW,
    }
    sentinel = target / "qa-preserve.txt"
    sentinel.write_text("User content", "ascii")

    def install(executable):
        print("Installing", executable.name, "into", target, flush=True)
        subprocess.run(
            [str(executable), "/S", "/PORTABLE", "/D=" + str(target)], **process
        )

    def uninstall():
        subprocess.run([str(target / "Uninstall.exe"), "/S"], **process)
        until = time.time() + 90
        while time.time() < until and any(p != sentinel for p in target.iterdir()):
            time.sleep(0.3)
        assert list(target.iterdir()) == [sentinel], (
            "Uninstaller left application files in " + str(target)
        )
        assert sentinel.read_text("ascii") == "User content"

    old = ROOT / "release/GFStory-Frontline-Echoes-1.0.0-Windows-x64-Setup.exe"
    manifest = target / "resources/app/package.json"
    legacy = target / "resources/app/game/data/stories/4b59d2cee80b03ffa380.json"
    if old.is_file() and old != setup:
        install(old)
        assert (
            json.loads(manifest.read_bytes())["version"] == "1.0.0" and legacy.exists()
        )
    install(setup)
    assert (
        json.loads(manifest.read_bytes())["version"] == version and not legacy.exists()
    )
    folder = target
    count = 0
    for line in (BUILD / "payload.nsh").read_text("utf-8-sig").splitlines():
        if match := re.fullmatch(r'SetOutPath "\$INSTDIR([^"]*)"', line):
            folder = target / match[1].lstrip("\\")
        elif match := re.fullmatch(r'File "/oname=([^"]+)" "([^"]+)"', line):
            actual = folder / match[1]
            assert actual.resolve().is_relative_to(target)
            assert checksum(actual) == checksum(Path(match[2])), actual
            count += 1
    print(f"Verified {count} installed files against the build inputs.", flush=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "tests/desktop_smoke.py"),
            "--exe",
            str(target / "GFStory.exe"),
        ],
        **process,
    )
    shutil.copy2(BUILD / "screens/title.jpg", ROOT / "release/标题画面.jpg")
    shutil.copy2(BUILD / "screens/wardrobe.jpg", ROOT / "release/人形换装.jpg")
    uninstall()
    if old.is_file() and old != setup:
        install(setup)
        assert json.loads(manifest.read_bytes())["version"] == version
        uninstall()
    sentinel.unlink()
    target.rmdir()
    print(
        "PASS: installation, payload integrity, offline gameplay, restart and uninstallation.",
        flush=True,
    )


if __name__ == "__main__":
    main()
