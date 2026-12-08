"""Build a self-contained, per-user, Simplified Chinese Windows x64 installer."""

import shutil
import subprocess
import json
from collections import defaultdict
from pathlib import Path, PureWindowsPath

from PyInstaller.utils.win32 import icon, versioninfo
from branding import create
from verify_content import verify

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
RUNTIME = BUILD / "tools/electron"
NSIS = BUILD / "tools/nsis/makensis.exe"
RELEASE = ROOT / "release"
VERSION = json.loads((ROOT / "package.json").read_bytes())["version"]
NAME = f"GFStory-Frontline-Echoes-{VERSION}-Windows-x64-Setup.exe"


def product_exe():
    exe = BUILD / "GFStory.exe"
    shutil.copy2(RUNTIME / "electron.exe", exe)
    icon.CopyIcons_FromIco(str(exe), [str(ROOT / "game/icon.ico")])
    strings = {
        "FileDescription": "前线回响",
        "FileVersion": VERSION,
        "InternalName": "GFStory",
        "OriginalFilename": "GFStory.exe",
        "ProductName": "GFStory 前线回响",
        "ProductVersion": VERSION,
    }
    metadata = versioninfo.VSVersionInfo(
        ffi=versioninfo.FixedFileInfo(
            filevers=tuple(map(int, VERSION.split("."))) + (0,),
            prodvers=tuple(map(int, VERSION.split("."))) + (0,),
            mask=0x3F,
            flags=0,
            OS=0x40004,
            fileType=1,
            subtype=0,
            date=(0, 0),
        ),
        kids=[
            versioninfo.StringFileInfo(
                [
                    versioninfo.StringTable(
                        "080404b0",
                        [versioninfo.StringStruct(k, v) for k, v in strings.items()],
                    )
                ]
            ),
            versioninfo.VarFileInfo(
                [versioninfo.VarStruct("Translation", [2052, 1200])]
            ),
        ],
    )
    versioninfo.write_version_info_to_executable(str(exe), metadata)
    return exe


def payload():
    files = {PureWindowsPath("GFStory.exe"): product_exe()}
    for p in RUNTIME.rglob("*"):
        rel = p.relative_to(RUNTIME)
        if not p.is_file() or p.name in {"electron.exe", "default_app.asar", "version"}:
            continue
        if rel.parts[0] == "locales" and p.name not in {
            "en-US.pak",
            "zh-CN.pak",
            "zh-TW.pak",
        }:
            continue
        files[PureWindowsPath(rel)] = p
    appdir = PureWindowsPath("resources/app")
    catalogs = json.loads((ROOT / "game/data/catalog.json").read_bytes())
    stories = {c["id"] + ".json" for c in catalogs["chapters"]}
    for sub in ("game", "desktop", "docs"):
        for p in (ROOT / sub).rglob("*"):
            if p.is_file() and p.suffix != ".part":
                if p.parent == ROOT / "game/data/stories" and p.name not in stories:
                    continue
                files[appdir / p.relative_to(ROOT)] = p
    for name in ("package.json", "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md"):
        files[appdir / name] = ROOT / name
    return files


def main():
    verify()
    create()
    files = payload()
    groups = defaultdict(list)
    for target, source in sorted(files.items()):
        groups[target.parent].append((target.name, source))
    install, remove = [], []
    dirs = set()
    for directory, items in groups.items():
        suffix = "" if str(directory) == "." else "\\" + str(directory)
        install.append('SetOutPath "$INSTDIR' + suffix + '"')
        install.append(
            "SetCompress off"
            if directory.name in {"media", "thumbs"}
            else "SetCompress auto"
        )
        for filename, source in items:
            install.append('File "/oname=' + filename + '" "' + str(source) + '"')
            remove.append('Delete "$INSTDIR' + suffix + "\\" + filename + '"')
        dirs.update([directory, *directory.parents])
    for d in sorted((d for d in dirs if str(d) != "."), key=lambda p: -len(p.parts)):
        remove.append('RMDir "$INSTDIR\\' + str(d) + '"')
    (BUILD / "payload.nsh").write_text("\n".join(install), encoding="utf-8-sig")
    (BUILD / "remove-payload.nsh").write_text("\n".join(remove), encoding="utf-8-sig")
    size = (sum(path.stat().st_size for path in files.values()) + 1023) // 1024
    RELEASE.mkdir(exist_ok=True)
    staging = BUILD / NAME
    subprocess.run(
        [
            str(NSIS),
            "/V2",
            "/INPUTCHARSET",
            "UTF8",
            "/DPROJECT=" + str(ROOT),
            "/DVERSION=" + VERSION,
            "/DOUTPUT=" + str(staging),
            "/DINSTALL_KB=" + str(size),
            str(ROOT / "installer/windows.nsi"),
        ],
        check=True,
    )
    staging.replace(RELEASE / NAME)
    print(f"{RELEASE / NAME}\n{len(files)} files; installed {size:,} KiB", flush=True)


if __name__ == "__main__":
    main()
