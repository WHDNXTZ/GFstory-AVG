from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
subprocess.run([root / ".build/tools/electron/electron.exe", root], check=True)
