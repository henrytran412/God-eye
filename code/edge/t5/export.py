"""Offline static ONNX export from pinned local COCO safetensors."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch
from transformers import AutoModelForObjectDetection


class Head(torch.nn.Module):
    def __init__(self, folder):
        super().__init__()
        self.net = AutoModelForObjectDetection.from_pretrained(
            folder, local_files_only=True, trust_remote_code=False, use_safetensors=True,
            attn_implementation="eager")
        print(folder, sum(p.numel() for p in self.net.parameters()), self.net.config.label2id["car"])

    def forward(self, data):
        out = self.net(pixel_values=data)
        return out.pred_boxes, out.logits


def check(path, data, expected):
    onnx.checker.check_model(str(path))
    opt = ort.SessionOptions()
    opt.inter_op_num_threads = opt.intra_op_num_threads = 1
    model = ort.InferenceSession(str(path), opt, providers=["CPUExecutionProvider"])
    actual = model.run(None, {model.get_inputs()[0].name: data.numpy()})
    # The encoder's top-k can return nearly tied queries in the opposite
    # order. Require a bijection and check both outputs under that same order.
    cost = sum(np.abs(ref.numpy()[0, :, None]-got[0, None, :]).max(-1)
               for ref, got in zip(expected, actual))
    order = cost.argmin(1)
    print("permuted", np.count_nonzero(order != np.arange(len(order))))
    assert np.unique(order).size == len(order)
    for ref, got in zip(expected, actual):
        got = got[:, order]
        print(path, got.shape, "max error", np.abs(ref.numpy()-got).max())
        np.testing.assert_allclose(ref.numpy(), got, atol=.003, rtol=.003)


def compare_dfine():
    """Check the converted release against the original publisher's tensors."""
    from safetensors.torch import load_file
    raw = torch.load("dfine_m_coco.pth", map_location="cpu", weights_only=True)
    reference = raw["ema"]["module"] if "ema" in raw else raw["model"]
    converted = load_file("dfine-medium-coco/model.safetensors")
    def digest(t):
        return t.numel(), hashlib.sha256(t.float().numpy().tobytes()).digest()
    a = Counter(digest(part) for key, v in reference.items()
                for part in (v.chunk(3) if "in_proj_" in key else [v]))
    b = Counter(digest(v) for v in converted.values())
    print("identical values ignoring tensor names and shapes", sum(n*k[0] for k,n in (a&b).items()),
          "of", sum(t.numel() for t in converted.values()))
    assert not b-a


@torch.no_grad()
def export(name):
    folder, size = {"rf": ("rf-detr-medium", 576), "df": ("dfine-medium-coco", 640)}[name]
    net = Head(Path(folder)).eval()
    torch.manual_seed(31)
    x = torch.rand(1, 3, size, size)
    samples = [torch.rand_like(x)]
    if name == "rf":
        mean = torch.tensor([.485, .456, .406])[None, :, None, None]
        std = torch.tensor([.229, .224, .225])[None, :, None, None]
        samples = [(torch.rand_like(x)-mean)/std for _ in range(2)]
    expected = [net(data) for data in samples]
    if name == "rf":
        # The bicubic antialiased positional encoding is constant at 576x576.
        # Freeze that tensor before tracing (opset 17 lacks antialiased resize).
        embed, = [m for m in net.modules() if hasattr(m, "interpolate_pos_encoding")]
        tokens = torch.zeros(1, 1+(size//embed.patch_size)**2, embed.position_embeddings.shape[-1])
        pos = embed.interpolate_pos_encoding(tokens, size, size)
        embed.interpolate_pos_encoding = lambda *_: pos
    path = name+".onnx"
    torch.onnx.export(net, x, path, input_names=["images"], output_names=["boxes", "logits"],
                      opset_version=17, dynamo=False)
    for data, outputs in zip(samples, expected):
        check(path, data, outputs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=["rf", "df", "both", "compare"])
    name = parser.parse_args().name
    if name == "compare":
        compare_dfine()
    else:
        for model in (["df", "rf"] if name == "both" else [name]):
            export(model)
