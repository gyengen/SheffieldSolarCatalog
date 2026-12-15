"""Read only this exact checkpoint as data, with no imports from the training repo."""

from pathlib import Path

import torch

from .neural import MODELS
from .neural import _sha256 as sha

EXPECTED = MODELS["yolo"]["sha256"]

# Inert records stand in for all serialized model types. The only allowed objects
# added to PyTorch's restricted reader here have no executable model methods.
MODULES = (
    "models.yolo.DetectionModel",
    "models.yolo.Detect",
    "models.common.Conv",
    "models.common.C3",
    "models.common.Concat",
    "models.common.SPPF",
    "models.common.Bottleneck",
    "torch.nn.modules.activation.SiLU",
    "torch.nn.modules.batchnorm.BatchNorm2d",
    "torch.nn.modules.container.ModuleList",
    "torch.nn.modules.container.Sequential",
    "torch.nn.modules.conv.Conv2d",
    "torch.nn.modules.pooling.MaxPool2d",
    "torch.nn.modules.upsampling.Upsample",
)


def extract(path):
    if sha(Path(path)) != EXPECTED:
        raise ValueError("This reader is specific to the supplied YOLOv5x checkpoint.")
    bindings = [(type(name.rsplit(".", 1)[1], (), {}), name) for name in MODULES]
    with torch.serialization.safe_globals(bindings):
        ckpt = torch.load(path, weights_only=True, map_location="cpu")
    model = ckpt["model"]
    state = {}
    params = 0

    def visit(obj, prefix=""):
        nonlocal params
        for kind in ("_parameters", "_buffers"):
            for key, tensor in getattr(obj, kind, {}).items():
                if tensor is None or key in obj._non_persistent_buffers_set:
                    continue
                if not isinstance(tensor, torch.Tensor) or prefix + key in state:
                    raise ValueError("Malformed state")
                value = tensor.detach()
                state[prefix + key] = value
                if kind == "_parameters":
                    params += value.numel()
        for key, member in obj._modules.items():
            if member is not None:
                visit(member, prefix + key + ".")

    visit(model)
    return model, state, params, ckpt
