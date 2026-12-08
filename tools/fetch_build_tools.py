"""Fetch pinned Windows build tools into the project cache."""

import base64
import hashlib
import shutil
import subprocess
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".build" / "tools"
ELECTRON = "45.6.1"


def download(url, file, algorithm, expected):
    def matches():
        with file.open("rb") as stream:
            return hashlib.file_digest(stream, algorithm).hexdigest() == expected

    if file.exists() and matches():
        return
    part = file.with_suffix(".download")
    with requests.get(url, stream=True, timeout=(20, 120)) as response:
        response.raise_for_status()
        with part.open("wb") as stream:
            for block in response.iter_content(1024 * 1024):
                stream.write(block)
    part.replace(file)
    if not matches():
        raise ValueError(f"Checksum mismatch: {file.name}")


def main():
    TOOLS.mkdir(parents=True, exist_ok=True)
    electron = TOOLS / "electron.zip"
    nsis = TOOLS / "nsis.7z"
    download(
        f"https://github.com/electron/electron/releases/download/v{ELECTRON}/electron-v{ELECTRON}-win32-x64.zip",
        electron,
        "sha256",
        "e7677a96d51a3c6f4eb6b3d9fc68600f50720e31b9d9ce2f5afab1bbe091348d",
    )
    with zipfile.ZipFile(electron) as archive:
        archive.extractall(TOOLS / "electron")
    print("Electron ready", flush=True)
    download(
        "https://github.com/electron-userland/electron-builder-binaries/releases/download/nsis-3.0.4.1/nsis-3.0.4.1.7z",
        nsis,
        "sha512",
        base64.b64decode(
            "VKMiizYdmNdJOWpRGz4trl4lD++BvYP2irAXpMilheUP0pc93iKlWAoP843Vlraj8YG19CVn0j+dCo/hURz9+Q=="
        ).hex(),
    )
    seven_zip = shutil.which("7z") or next(
        (
            str(p)
            for p in [
                Path("C:/Program Files/7-Zip/7z.exe"),
                Path("C:/Program Files/7-Zip-Zstandard/7z.exe"),
                Path("D:/Tools/7-zip/7z.exe"),
            ]
            if p.exists()
        ),
        None,
    )
    if not seven_zip:
        raise SystemExit("7-Zip is required to extract the NSIS build tool.")
    subprocess.run(
        [seven_zip, "x", "-y", "-o" + str(TOOLS / "nsis"), str(nsis)],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    print("NSIS ready", flush=True)


if __name__ == "__main__":
    main()
