import subprocess
import sys

import pytest

APP = """
import threading
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication([])
window = QWidget()
window.winId()
def listen():
    import unarguable.procloop
thread = threading.Thread(target=listen)
thread.start()
thread.join()
print("quitting", flush=True)
"""


@pytest.mark.skipif(sys.platform != "win32", reason="Windows")
def test_quitting_after_listening_does_not_crash():
    import os
    env = {**os.environ, "QT_QPA_PLATFORM": "windows"}   # the crash needs Qt's real Windows side
    done = subprocess.run([sys.executable, "-c", APP], capture_output=True, text=True, env=env, timeout=60)
    assert (done.stdout.strip(), done.returncode) == ("quitting", 0), done.stderr[-500:]
