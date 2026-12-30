import hashlib
from io import BytesIO

import pytest

from ssc import neural


def test_default_pin(tmp_path, monkeypatch):
    monkeypatch.delenv("SSC_UNET_MODEL_SHA256", raising=False)
    monkeypatch.delenv("SSC_UNET_CHECKPOINT", raising=False)
    monkeypatch.setenv("SSC_MODEL_CACHE_DIR", str(tmp_path))
    assert (
        neural.expected_digest()
        == "d4d03268110740b212e96a269be2632a65a12aa128439a03ada730e15ff53cd2"
    )
    f = tmp_path / "unet_model.pth"
    f.write_bytes(b"wrong")
    with pytest.raises(ValueError, match="SHA-256"):
        neural.ensure_checkpoint()
    f.unlink()
    monkeypatch.delenv("SSC_UNET_MODEL_URL", raising=False)
    monkeypatch.setattr(neural, "urlopen", lambda *a, **k: BytesIO(b"wrong"))
    with pytest.raises(ValueError, match="SHA-256"):
        neural.ensure_checkpoint()
    assert not list(tmp_path.iterdir())
    monkeypatch.setitem(neural.UNET, "sha256", hashlib.sha256(b"ok").hexdigest())
    monkeypatch.setattr(neural, "urlopen", lambda *a, **k: BytesIO(b"ok"))
    assert neural.ensure_checkpoint() == f
    assert neural.ensure_checkpoint().read_bytes() == b"ok"


def test_download_model_api_and_cli(tmp_path, monkeypatch, capsys):
    import ssc
    from ssc import cli

    monkeypatch.delenv("SSC_UNET_MODEL_SHA256", raising=False)
    monkeypatch.delenv("SSC_UNET_CHECKPOINT", raising=False)
    monkeypatch.delenv("SSC_UNET_MODEL_URL", raising=False)
    monkeypatch.setenv("SSC_MODEL_CACHE_DIR", str(tmp_path))
    monkeypatch.setitem(neural.UNET, "sha256", hashlib.sha256(b"ok").hexdigest())
    monkeypatch.setattr(neural, "urlopen", lambda *a, **k: BytesIO(b"ok"))

    path = ssc.download_model()
    assert path == tmp_path / "unet_model.pth"

    def fail_if_called(*args, **kwargs):
        raise AssertionError("should not re-download cached checkpoint")

    monkeypatch.setattr(neural, "urlopen", fail_if_called)
    assert cli.main(["download-model"]) == 0
    assert capsys.readouterr().out.strip() == str(path)


def test_registry_download_target():
    import json
    import re
    from importlib.resources import files

    assert neural.DEFAULT_CHECKPOINT_URL.endswith("/models-2026-12-15/unet_model.pth")
    assert neural.CHECKPOINT_FILENAME == "unet_model.pth"
    registry = json.loads(files("ssc").joinpath("models.json").read_text(encoding="utf-8"))
    digests = {}
    for name, info in registry["models"].items():
        digests[f"models.{name}.sha256"] = info["sha256"]
    digests["inference_note.sha256"] = registry["inference_note"]["sha256"]
    for ref_name, ref in registry["reference_code"].items():
        for fname, sha in ref.get("files_sha256", {}).items():
            digests[f"reference_code.{ref_name}.{fname}"] = sha
    digests["verified_baseline.wheel.sha256"] = registry["verified_baseline"]["wheel"]["sha256"]
    digests["verified_baseline.module_sha256"] = registry["verified_baseline"]["module_sha256"]
    for key, val in digests.items():
        assert isinstance(val, str) and re.fullmatch(r"[0-9a-f]{64}", val), (
            f"Invalid SHA-256 for {key}: {val!r}"
        )
