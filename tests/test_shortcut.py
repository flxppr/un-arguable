import subprocess
import sys

import pytest

from unarguable import shortcut


@pytest.fixture
def menu(tmp_path):
    written = []

    def write(link, exe):
        written.append(exe.name)
        link.write_text(str(exe))

    link, note = tmp_path / "menu" / "Un-arguable.lnk", tmp_path / "home" / "note.txt"

    def start(name):
        return shortcut.ensure(tmp_path / name, link, note, write)

    return start, link, written


def test_made_once(menu):
    start, link, written = menu
    assert [start("a.exe"), start("a.exe")] == [True, False]
    assert written == ["a.exe"] and link.exists()


def test_deleted_stays_deleted_even_after_moving(menu):
    start, link, written = menu
    start("a.exe")
    link.unlink()
    assert not start("a.exe") and not start("b.exe") and not link.exists()


def test_follows_a_moved_folder(menu):
    start, link, written = menu
    start("a.exe")
    assert not start("b.exe")   # repaired, not new
    assert link.read_text().endswith("b.exe")


def test_nothing_when_running_from_the_source():
    assert shortcut.ensure() is False


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_windows_can_read_the_real_thing(tmp_path):
    # in its own Python, on a thread, as in the app
    code = f"""
import threading
from pathlib import Path
from unarguable import shortcut
link, exe, got = Path({str(tmp_path / 'ü link.lnk')!r}), Path({sys.executable!r}), []
def work():
    shortcut.write(link, exe)
    from comtypes import CoCreateInstance
    from comtypes.persist import IPersistFile
    from comtypes.shelllink import IShellLinkW, ShellLink
    shell = CoCreateInstance(ShellLink._reg_clsid_, IShellLinkW)
    shell.QueryInterface(IPersistFile).Load(str(link), 0)
    got.append(shell.GetPath(0))
t = threading.Thread(target=work); t.start(); t.join()
print(Path(got[0]).samefile(exe))
"""
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert (done.stdout.strip(), done.returncode) == ("True", 0), done.stderr[-800:]
