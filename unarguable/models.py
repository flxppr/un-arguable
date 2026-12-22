"""The two speech models, downloaded once into ~/.un-arguable/models.

After that nothing here touches the network: your voice chat is transcribed
on this PC and the audio is never saved.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import tarfile
import urllib.request
from pathlib import Path
from typing import Callable

log = logging.getLogger(__name__)

HOME = Path.home() / ".un-arguable"
BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
MODELS = {   # name -> (file to download, what it becomes, SHA-256 of the download)
    "vad": ("silero_vad.onnx", "silero_vad.onnx", "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6"),
    "asr": ("sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2",
            "sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8", "a2bc508667e1016024d4a335627c1f3d866a0b9e70a2279fed299b18e756e3d1"),
}


def present(root: Path | None = None) -> bool:
    root = root or HOME / "models"
    return all((root / local).exists() for _, local, _ in MODELS.values())


def ensure(name: str, root: Path | None = None, base: str = BASE,
           tell: Callable[[str], None] = log.info) -> Path:
    """Path of a model, downloading and unpacking it the first time. `tell` hears how far it is."""
    file, local, sha256 = MODELS[name]
    root = root or HOME / "models"
    root.mkdir(parents=True, exist_ok=True)
    target = root / local
    if target.exists():
        return target
    tmp, unpack = root / (file + ".part"), root / (local + ".unpack")
    digest, done, told = hashlib.sha256(), 0, -1
    try:
        with urllib.request.urlopen(base + file, timeout=60) as resp, open(tmp, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            while chunk := resp.read(1 << 20):
                out.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                if total and (percent := done * 100 // total) != told:
                    told = percent
                    tell(f"Getting the speech model: {percent}%")
        if digest.hexdigest() != sha256:
            raise RuntimeError(f"{file} isn't the file this version expects (SHA-256 {digest.hexdigest()})")
        if file.endswith(".tar.bz2"):
            tell("Unpacking the speech model")
            # unpack beside the target and move it in place, so a stopped unpack
            # never looks like a finished model
            shutil.rmtree(unpack, ignore_errors=True)
            with tarfile.open(tmp) as tar:
                tar.extractall(unpack, filter="data")
            (unpack / local).rename(target)
        else:
            tmp.replace(target)
    finally:
        tmp.unlink(missing_ok=True)
        shutil.rmtree(unpack, ignore_errors=True)
    return target
