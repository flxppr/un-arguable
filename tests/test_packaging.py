import os
import struct
import subprocess
import sys

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from unarguable import icon, single  # noqa: E402


@pytest.fixture(scope="module")
def qt():
    yield QApplication.instance() or QApplication([])


def test_the_icon_file_has_every_size(qt, tmp_path):
    path = tmp_path / "a.ico"
    icon.write_ico(path)
    data = path.read_bytes()
    assert struct.unpack("<HHH", data[:6]) == (0, 1, len(icon.SIZES))
    for i, size in enumerate(icon.SIZES):
        length, offset = struct.unpack("<II", data[6 + 16 * i + 8:6 + 16 * i + 16])
        picture = QImage.fromData(data[offset:offset + length], "PNG")
        assert (picture.width(), picture.height()) == (size, size)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_a_second_copy_knows_it_is_second():
    name = f"un-arguable-test-{os.getpid()}"
    assert single.first_copy(name)
    code = f"from unarguable.single import first_copy; print(first_copy({name!r}))"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.strip() == "False"
