"""Verification-only YOLOv5x forward pass on SSC-normalised HMI continuum.

Read tensors into inert records and do forward operations explicitly with
PyTorch. No model code is imported from a checkpoint, Hub or Git checkout.
The pinned reference graph is described in models.json.
"""

import numpy as np
import torch
import torch.nn.functional as F

from ._yolo_weights import extract
from .neural import _normalise


def layers(block):
    return list(block._modules.values())


def conv(x, block):
    w = block._parameters["weight"].float()
    b = block._parameters.get("bias")
    return F.conv2d(
        x,
        w,
        b.float() if b is not None else None,
        block.stride,
        block.padding,
        block.dilation,
        block.groups,
    )


def execute(block, x):
    op = type(block).__name__
    sub = block._modules
    if op == "Conv":
        bn = sub["bn"]
        z = conv(x, sub["conv"])
        assert type(sub["act"]).__name__ == "SiLU" and bn.eps == 0.001
        return F.silu(
            F.batch_norm(
                z,
                bn._buffers["running_mean"].float(),
                bn._buffers["running_var"].float(),
                bn._parameters["weight"].float(),
                bn._parameters["bias"].float(),
                training=False,
                eps=bn.eps,
            )
        )
    if op == "Bottleneck":
        y = execute(sub["cv2"], execute(sub["cv1"], x))
        return x + y if block.add else y
    if op == "C3":
        a = execute(sub["cv1"], x)
        for layer in layers(sub["m"]):
            a = execute(layer, a)
        return execute(sub["cv3"], torch.cat([a, execute(sub["cv2"], x)], dim=1))
    if op == "SPPF":
        items = [execute(sub["cv1"], x)]
        pool = sub["m"]
        for _ in range(3):
            items.append(F.max_pool2d(items[-1], pool.kernel_size, pool.stride, pool.padding))
        return execute(sub["cv2"], torch.cat(items, dim=1))
    if op == "Upsample":
        assert block.mode == "nearest" and block.scale_factor == 2
        return F.interpolate(x, scale_factor=2, mode="nearest")
    if op == "Concat":
        return torch.cat(x, dim=block.d)
    if op == "Detect":
        decoded = []
        for k, (feature, head) in enumerate(zip(x, layers(sub["m"]), strict=True)):
            stride = float(block.stride[k])
            anchors = block._buffers["anchors"][k].float() * stride
            arr = conv(feature, head)
            h, w = arr.shape[-2:]
            pred = arr.reshape(3, 14, h, w).permute(0, 2, 3, 1).sigmoid()
            rows, cols = torch.meshgrid(torch.arange(h), torch.arange(w), indexing="ij")
            grid = torch.stack((cols, rows), dim=-1).float() - 0.5
            center = (pred[..., :2] * 2 + grid) * stride
            size = (2 * pred[..., 2:4]).square() * anchors[:, None, None, :]
            decoded.append(torch.cat([center, size, pred[..., 4:]], dim=-1).reshape(-1, 14))
        return torch.cat(decoded)
    raise ValueError(op)


@torch.inference_mode()
def forward(model, grey):
    # Square input, reduced exactly fourfold. Bilinear sampling averages the
    # central four pixel centres in every 4 x 4 block before 8-bit rounding.
    assert grey.shape == (4096, 4096) and grey.dtype == np.uint8
    z = grey.reshape(1024, 4, 1024, 4)[:, 1:3, :, 1:3].sum(axis=(1, 3), dtype=np.uint16)
    im = torch.from_numpy(((z + 2) // 4).astype(np.float32)).div(255)[None, None].repeat(1, 3, 1, 1)
    features = []
    for index, layer in enumerate(layers(model._modules["model"])):
        assert layer.i == index
        x = (
            im
            if index == 0
            else features[layer.f]
            if isinstance(layer.f, int)
            else [features[j] for j in layer.f]
        )
        features.append(execute(layer, x))
    y = features[-1]
    assert y.shape == (64512, 14) and torch.isfinite(y).all()
    return y


def intersects(a, b, extra=0):
    return min(a[2], b[2]) + extra > max(a[0], b[0]) and min(a[3], b[3]) + extra > max(a[1], b[1])


def boxes(pred, names):
    """Reproduce the CLI thresholds with greedy suppression at IoU > 0.

    First suppress per class in continuous coordinates. Then suppress
    across classes on rounded, clipped full-resolution inclusive boxes.
    """
    prob, ids = (pred[:, 5:] * pred[:, 4:5]).max(dim=1)
    candidates = torch.nonzero(prob > 0.25).flatten().tolist()
    kept = []
    for i in sorted(candidates, key=lambda k: -float(prob[k])):
        p = pred[i, :4]
        box = torch.cat([p[:2] - 0.5 * p[2:], p[:2] + 0.5 * p[2:]]).tolist()
        code = names[int(ids[i])]
        if not any(label == code and intersects(box, b) for b, label, _ in kept):
            kept.append((box, code, float(prob[i])))
        if len(kept) >= 1000:
            break
    selected = []
    for b, code, score in kept:
        xy = np.rint(np.clip(np.asarray(b) * 4, 0, 4096)).astype(int).tolist()
        if not any(intersects(xy, r[:4], 1) for r in selected):
            selected.append([*xy, code, score])
    return selected, dict(
        raw_candidates=len(candidates),
        after_per_class=len(kept),
        group_boxes=len(selected),
        max_score=float(prob.max()),
    )


def predict_groups(path, data, mask):
    """Return top-origin pixel boxes using the mean quiet background."""
    model, state, n, _ = extract(path)
    if n != 86271646 or len(state) != 745 or list(model.names.values()) != list("ABCDEFGHJ"):
        raise ValueError("Unexpected YOLOv5x model layout")
    grey = np.rint(_normalise(data) * 255).astype(np.uint8)
    quiet = np.isfinite(data[::-1]) & ~mask[::-1]
    if not quiet.any():
        raise ValueError("No finite background for YOLO")
    source = np.where(mask[::-1], grey, np.uint8(np.rint(grey[quiet].mean())))
    return boxes(forward(model, source), model.names)[0]
