import hashlib
import json
from io import BytesIO
from types import SimpleNamespace

import numpy as np
import pytest

from ssc import neural, yolo_check
from ssc.yolo_check import MissingHarpError, match_groups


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


def box(x, y):
    return [x, y, x + 1, y + 1, "A", 0.7]


def test_bitmap_and_numbering():
    m = np.eye(2, dtype=bool)
    patches = [(1335, 0, 0, m), (1336, 14, 0, m), (0, 8, 0, m)]
    boxes = [box(x, 9) for x in (12, 3, 1, 0, 8)]
    report = match_groups(boxes, patches, (10, 16))
    assert [r["id"] for r in report["missing"]] == [
        "NOAA1335_yolo_1",
        "NOAA1335_yolo_2",
        "NOAA1336_yolo_1",
    ]
    assert report == match_groups(boxes[::-1], patches[::-1], (10, 16))
    assert match_groups([box(0, 9)], [], (10, 16))["missing"][0]["id"] == "UNKNOWN_yolo_1"
    assert not match_groups([], patches, (10, 16))["missing"]


def test_error_preserves_report(tmp_path, monkeypatch):
    pytest.importorskip("torch")
    from datetime import datetime

    from ssc import _yolo

    obs = SimpleNamespace(
        prepared=lambda: (np.zeros((10, 16)), None), time=datetime(2023, 7, 1), harps=[]
    )
    monkeypatch.setattr(yolo_check, "verify_pair", lambda *_: None)
    monkeypatch.setattr(neural, "ensure_checkpoint", lambda: "model")
    monkeypatch.setattr(neural, "_sha256", lambda _: neural.MODELS["yolo"]["sha256"])
    monkeypatch.setattr(
        yolo_check, "predict_full_disk", lambda *a, **k: (np.zeros((10, 16), bool), None, None)
    )
    monkeypatch.setattr(_yolo, "predict_groups", lambda *_: [box(1, 3)])
    p = tmp_path / "report.json"
    with pytest.raises(MissingHarpError, match="UNKNOWN_yolo_1") as exc:
        yolo_check.check_observation(obs, "yolo.pt", report_path=p)
    assert json.loads(p.read_text()) == exc.value.report
    assert exc.value.report["harp_member_codes"] == [33, 34]


def test_registry_download_target():
    assert neural.DEFAULT_CHECKPOINT_URL.endswith("/models-2026-12-15/unet_model.pth")
    assert neural.CHECKPOINT_FILENAME == "unet_model.pth"
