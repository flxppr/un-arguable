import hashlib
import io
import tarfile

import pytest

from unarguable import models


@pytest.fixture
def shop(tmp_path, monkeypatch):
    """A folder that stands in for the download site, with a tiny model in it."""
    site = tmp_path / "site"
    site.mkdir()
    with tarfile.open(site / "big.tar.bz2", "w:bz2") as tar:
        info = tarfile.TarInfo("big/weights.bin")
        info.size = 5
        tar.addfile(info, io.BytesIO(b"hello"))
    sha = hashlib.sha256((site / "big.tar.bz2").read_bytes()).hexdigest()
    monkeypatch.setattr(models, "MODELS", {"asr": ("big.tar.bz2", "big", sha)})
    return site.as_uri() + "/", tmp_path / "models"


def test_downloads_once_and_tells_how_far_it_is(shop):
    base, root = shop
    said = []
    path = models.ensure("asr", root, base, said.append)
    assert (path / "weights.bin").read_bytes() == b"hello" and models.present(root)
    assert said == ["Getting the speech model: 100%", "Unpacking the speech model"]
    assert models.ensure("asr", root, "nowhere:/") == path      # no second download
    assert [p.name for p in root.iterdir()] == ["big"]           # nothing left lying around


def test_a_wrong_file_is_refused(shop, monkeypatch):
    base, root = shop
    monkeypatch.setattr(models, "MODELS", {"asr": ("big.tar.bz2", "big", "0" * 64)})
    with pytest.raises(RuntimeError, match="isn't the file"):
        models.ensure("asr", root, base)
    assert not models.present(root) and list(root.iterdir()) == []
