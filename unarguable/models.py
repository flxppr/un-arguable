"""The models it listens with, downloaded once into ~/.un-arguable/models.

After that nothing here touches the network: your voice chat is transcribed
on this PC and the audio is never saved.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import urllib.request
from pathlib import Path
from typing import Callable

log = logging.getLogger(__name__)

HOME = Path.home() / ".un-arguable"
SILERO = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
# One fixed version of the page. Its author replaces the current files now and then, and a file that isn't
# the expected one is refused, so with a link that follows along new installs would stop working.
PARAKEET = ("https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8/resolve/"
            "47ae16ffe8296c615b38407145d645adf5f9e8c0/")
VOICES = ("https://huggingface.co/csukuangfj/speaker-embedding-models/resolve/"
          "7829dca2f727a909e19d85983779c16db91a8f98/")
LAUGHS = ("https://huggingface.co/k2-fsa/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19/resolve/"
          "efe3a5cfad74e56598d855d055006903adc00e38/")
MODELS = {   # name -> (what it becomes, where it's from, {file: (bytes, SHA-256)})
    "vad": ("silero_vad.onnx", SILERO, {
        "silero_vad.onnx": (643_854, "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6"),
    }),
    "asr": ("sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8", PARAKEET, {
        "encoder.int8.onnx": (653_312_901, "269c3819b33395c9a85b68afa6378d76cb52ccb2f38cb9e657285c23e0a1ebe8"),
        "decoder.int8.onnx": (11_845_274, "0222a86147299d4dee90edf95b6d13827edb42ad8b7c9cf0b2582f030937c0b5"),
        "joiner.int8.onnx": (6_355_277, "cbd02f3696e9944970111fb439d9c3fd365a80374565f13f2b9c7007d253fc98"),
        "tokens.txt": (93_939, "d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d"),
    }),
    "voices": ("wespeaker_en_voxceleb_resnet34_LM.onnx", VOICES, {
        "wespeaker_en_voxceleb_resnet34_LM.onnx":
            (26_530_589, "ce2c5db3fb2c438f1d58de35577c951bc27ea0d41ef74968de4a480a1a59e39b"),
    }),
    "laughs": ("ced-tiny", LAUGHS, {
        "model.int8.onnx": (6_133_417, "73aa22e783115f6a4ae169b36089907e07d0fd44795595eddea9c1bfc74cc945"),
        "class_labels_indices.csv": (14_675, "cdd1049833c4b86127c2773ac0d14a2754b6a6d0d1798002ed5c66e699708429"),
    }),
}
EXTRA = {"voices": "voice", "laughs": "laughter"}   # it still works without these, and they can be turned off


def present(root: Path | None = None) -> bool:
    root = root or HOME / "models"
    return all((root / local).exists() for name, (local, _, _) in MODELS.items() if name not in EXTRA)


def ensure(name: str, root: Path | None = None, base: str | None = None,
           tell: Callable[[str], None] = log.info) -> Path:
    """Path of a model, downloading it the first time. `tell` hears how far it is."""
    local, source, files = MODELS[name]
    root = root or HOME / "models"
    root.mkdir(parents=True, exist_ok=True)
    target, coming = root / local, root / (local + ".download")
    if target.exists():
        return target
    total, done, told = sum(size for size, _ in files.values()), 0, -1
    # collected beside the target and moved in place at the end, so a stopped
    # download never looks like a finished model
    shutil.rmtree(coming, ignore_errors=True)
    coming.mkdir()
    try:
        for file, (_, sha256) in files.items():
            digest = hashlib.sha256()
            with urllib.request.urlopen((base or source) + file, timeout=60) as resp, open(coming / file, "wb") as out:
                while chunk := resp.read(1 << 20):
                    out.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    if (percent := done * 100 // total) != told:
                        told = percent
                        tell(f"Getting the {EXTRA.get(name, 'speech')} model: {percent}%")
            if digest.hexdigest() != sha256:
                raise RuntimeError(f"{file} isn't the file this version expects (SHA-256 {digest.hexdigest()})")
        (coming / local if local in files else coming).rename(target)
    finally:
        shutil.rmtree(coming, ignore_errors=True)
    return target
