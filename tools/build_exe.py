"""Build dist\\un-arguable\\un-arguable.exe, and a zip of the folder to share.

    .venv\\Scripts\\pip install -e .[build]
    .venv\\Scripts\\python tools\\build_exe.py

It's a folder with an .exe in it, because a single file would have to unpack
itself on every start. The speech model isn't inside: it downloads once.
"""

import shutil
import subprocess
import sys
from importlib.metadata import distribution
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PACKED = ("cffi", "comtypes", "numpy", "pycparser", "pyinstaller", "setuptools", "sherpa-onnx", "soundcard")


def add_licenses(folder: Path) -> None:
    """The licenses of what's in the folder travel with it."""
    shutil.copy(ROOT / "LICENSE", folder / "LICENSE.txt")
    shutil.copy(ROOT / "tools" / "THIRD-PARTY.txt", folder)
    (folder / "licenses").mkdir()
    shutil.copy(Path(sys.base_prefix) / "LICENSE.txt", folder / "licenses" / "python.txt")
    for name in PACKED:
        texts = [f for f in distribution(name).files if ".dist-info" in f.parts[0]
                 and any(word in f.name.upper() for word in ("LICENSE", "COPYING"))]
        if not texts:
            raise SystemExit(f"no license text found for {name}")
        joined = "\n\n".join(f"--- {'/'.join(f.parts[1:])}\n\n" + Path(f.locate()).read_text("utf-8", "replace")
                             for f in texts)
        (folder / "licenses" / f"{name}.txt").write_text(joined, "utf-8")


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
    add_licenses(folder)
    zipped = shutil.make_archive(str(dist / "un-arguable-windows"), "zip", dist, "un-arguable")
    size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
    print(f"built {folder / 'un-arguable.exe'} ({size / 1e6:.0f} MB, zipped {Path(zipped).stat().st_size / 1e6:.0f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
