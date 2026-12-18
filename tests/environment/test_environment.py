"""One module for installation and effective user settings, without model downloads."""

import json
import os
import tempfile
from pathlib import Path

import numpy as np
import pytest

import ssc
from ssc import neural
from ssc.planning import hardware


def test_cpu(request):
    """Run a small double-precision calculation on the CPU."""
    data = np.arange(1024, dtype=np.float64)
    request.node.user_properties.append(("Logical CPUs", os.cpu_count() or 0))
    assert np.dot(data, data) == 1023 * 1024 * 2047 // 6


def test_directories(request):
    """Write and remove a private probe in the closest existing parent of each target."""
    dirs = json.loads(os.getenv("SSC_VERIFY_DIRS", '{"working_dir":"."}'))
    for key, folder in dirs.items():
        p = Path(folder)
        while not p.exists() and p != p.parent:
            p = p.parent
        try:
            with tempfile.TemporaryFile(dir=p) as handle:
                handle.write(b"ssc")
                handle.flush()
        except OSError:
            pytest.fail(f"Cannot write {key}. Check permissions or configure a writable directory.")
    request.node.user_properties.append(("Writable targets", len(dirs)))


def test_torch(request):
    torch = pytest.importorskip("torch")
    request.node.user_properties.append(("PyTorch", str(torch.__version__)))
    assert torch.equal(torch.arange(4).square(), torch.tensor([0, 1, 4, 9]))


def test_requested_device(request):
    device = os.getenv("SSC_DEVICE", "auto")
    if device == "auto":
        pytest.importorskip("torch")
    diagnostics = ssc.check_environment(device)
    resolved = diagnostics["device"]
    if not resolved:
        pytest.fail(
            "The selected device is unavailable. Check PyTorch and choose a valid device with ssc.configure(device='auto')."
        )
    import torch

    request.node.user_properties.append(("Selected device", resolved))
    assert torch.ones(8, device=resolved).sum().item() == 8


def test_cuda_parity(request):
    torch = pytest.importorskip("torch")
    selected = os.getenv("SSC_DEVICE", "auto")
    if selected == "cpu" or not torch.cuda.is_available():
        pytest.skip("CUDA not selected or unavailable")
    try:
        device = hardware(selected)
    except RuntimeError:
        pytest.skip("Requested CUDA device unavailable")
    free, total = torch.cuda.mem_get_info(device)
    request.node.user_properties.extend([("Free GPU bytes", free), ("Total GPU bytes", total)])
    assert 0 < free <= total
    x = torch.arange(64, dtype=torch.float64).reshape(8, 8)
    y = x.to(device)
    torch.testing.assert_close((y @ y.T).cpu(), x @ x.T, rtol=0, atol=0)


def test_checkpoint_digest(request, monkeypatch):
    path = neural._checkpoint_path()
    if not path.is_file():
        if os.getenv("SSC_UNET_CHECKPOINT"):
            pytest.fail("Configured U-Net checkpoint does not exist. Check SSC_UNET_CHECKPOINT.")
        pytest.skip("No cached U-Net weights. Install the checkpoint before trained inference.")
    expected = neural.expected_digest()
    if not expected or path.stat().st_size == 0 or neural._sha256(path).lower() != expected.lower():
        pytest.fail("U-Net digest mismatch. Check the configured checkpoint and approved SHA-256.")
    request.node.user_properties.append(("Verified checkpoint SHA-256", expected.lower()))

    # Exercise the production loader only after local verification. Never fetch
    # a replacement, even if a concurrent process removes the file.
    try:
        import torch
    except ModuleNotFoundError as exc:
        if exc.name != "torch":
            raise
        request.node.user_properties.append(("Checkpoint inference", "skipped"))
        return

    def deny_transfer(*args, **kwargs):
        pytest.fail("The local checkpoint disappeared before loading.")

    monkeypatch.setattr(neural, "urlopen", deny_transfer)
    device = hardware(os.getenv("SSC_DEVICE", "auto"))
    with torch.random.fork_rng(devices=[]), torch.inference_mode():
        model, _, _ = neural.load_model(device=device)
        try:
            probe = torch.linspace(0, 1, 64 * 64, device=device).reshape(1, 1, 64, 64)
            prediction = model(probe)
            assert prediction.shape == probe.shape and torch.isfinite(prediction).all()
            lo, hi = prediction.amin().item(), prediction.amax().item()
            request.node.user_properties.extend(
                [
                    ("Inference device", device),
                    ("Minimum probability", lo),
                    ("Maximum probability", hi),
                ]
            )
            assert 0 <= lo <= hi <= 1
            request.node.user_properties.append(("Checkpoint inference", "passed"))
        finally:
            neural.clear_model_cache()
