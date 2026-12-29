import hashlib
import re

import pytest

from unarguable import models


@pytest.fixture
def shop(tmp_path, monkeypatch):
    """A folder that stands in for the download site, with two tiny models in it."""
    site = tmp_path / "site"
    site.mkdir()

    def file(name, data):
        (site / name).write_bytes(data)
        return {name: (len(data), hashlib.sha256(data).hexdigest())}

    monkeypatch.setattr(models, "MODELS", {
        "vad": ("small.onnx", "nowhere:/", file("small.onnx", b"hi")),
        "asr": ("big", "nowhere:/", file("weights.bin", b"hello") | file("words.txt", b"a b c")),
    })
    return site, tmp_path / "models"


def test_downloads_once_and_tells_how_far_it_is(shop):
    site, root = shop
    said = []
    path = models.ensure("asr", root, site.as_uri() + "/", said.append)
    assert (path / "weights.bin").read_bytes() == b"hello" and (path / "words.txt").read_bytes() == b"a b c"
    assert said == ["Getting the speech model: 50%", "Getting the speech model: 100%"]   # over both files
    assert models.ensure("asr", root) == path                    # no second download
    assert not models.present(root)                              # the other one is still missing
    assert models.ensure("vad", root, site.as_uri() + "/").read_bytes() == b"hi" and models.present(root)
    assert sorted(p.name for p in root.iterdir()) == ["big", "small.onnx"]   # nothing left lying around


def test_a_wrong_file_is_refused(shop):
    site, root = shop
    (site / "words.txt").write_bytes(b"other")                   # the last one, after the others were fine
    with pytest.raises(RuntimeError, match="words.txt isn't the file"):
        models.ensure("asr", root, site.as_uri() + "/")
    assert not models.present(root) and list(root.iterdir()) == []


def test_what_a_stopped_download_left_is_not_a_model(shop):
    site, root = shop
    (root / "big.download").mkdir(parents=True)
    (root / "big.download" / "weights.bin").write_bytes(b"he")
    assert not (root / "big").exists()
    assert (models.ensure("asr", root, site.as_uri() + "/") / "weights.bin").read_bytes() == b"hello"
    assert [p.name for p in root.iterdir()] == ["big"]


def test_it_works_without_the_extra_models(shop, monkeypatch):
    site, root = shop
    monkeypatch.setitem(models.MODELS, "voices", ("voice.onnx", "nowhere:/", {"voice.onnx": (1, "0" * 64)}))
    for name in ("vad", "asr"):
        models.ensure(name, root, site.as_uri() + "/")
    assert models.present(root) and not (root / "voice.onnx").exists()


def test_the_models_come_from_fixed_versions():
    _, _, files = models.MODELS["asr"]
    for name in ("asr", *models.EXTRA):   # not "main", which moves
        assert re.fullmatch(r"https://huggingface\.co/.+/resolve/[0-9a-f]{40}/", models.MODELS[name][1])
    assert {"encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"} == set(files)
