"""Build dist\\un-arguable\\un-arguable.exe, and a zip of the folder to share.

    .venv\\Scripts\\pip install -e .[build]
    .venv\\Scripts\\python tools\\build_exe.py

It's a folder with an .exe in it, because a single file would have to unpack
itself on every start. The speech model isn't inside: it downloads once.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> int:
    from PySide6.QtGui import QGuiApplication

    from unarguable.icon import write_ico

    app = QGuiApplication([])  # noqa: F841  (fonts need one)
    build, dist = ROOT / "build", ROOT / "dist"
    build.mkdir(exist_ok=True)
    write_ico(build / "icon.ico")
    code = subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--log-level", "WARN",
        "--name", "un-arguable", "--icon", str(build / "icon.ico"),
        "--distpath", str(dist), "--workpath", str(build), "--specpath", str(build), "--paths", str(ROOT),
        "--collect-all", "sherpa_onnx", "--collect-data", "soundcard", "--hidden-import", "comtypes.stream",
        "--exclude-module", "tkinter", "--exclude-module", "pytest", str(ROOT / "tools" / "app.py"),
    ], cwd=ROOT).returncode
    if code:
        return code
    folder = dist / "un-arguable"
    shutil.copy(ROOT / "LICENSE", folder / "LICENSE.txt")
    zipped = shutil.make_archive(str(dist / "un-arguable-windows"), "zip", dist, "un-arguable")
    size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
    print(f"built {folder / 'un-arguable.exe'} ({size / 1e6:.0f} MB, zipped {Path(zipped).stat().st_size / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
