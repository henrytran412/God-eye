"""Compare one saved Jetson training input/output per engine against CPU ONNX."""
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort


def check(root, name):
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = opt.inter_op_num_threads = 1
    session = ort.InferenceSession(str(root/(name+".onnx")), opt, providers=["CPUExecutionProvider"])
    with np.load(root/(name+"-check.npz"), allow_pickle=False) as saved:
        outputs = session.run(None, {"images": saved["images"]})
        if name == "yolo":
            for desc, ref in zip(session.get_outputs(), outputs):
                got = saved[desc.name]
                print(name, desc.name, "maximum absolute error", np.abs(ref-got).max())
                np.testing.assert_allclose(ref, got, atol=.005, rtol=.005)
        else:
            boxes, logits = outputs
            compare(boxes[0], logits[0], saved["boxes"][0], saved["logits"][0],
                    3 if name == "rf" else 2, name)


def compare(boxes, logits, other, scores, car, name):
    # Proposal indices can swap in top-k. Compare the returned set both ways.
    prob = 1/(1+np.exp(-logits[:, car]))
    alt = 1/(1+np.exp(-scores[:, car]))
    diff = np.abs(boxes[:, None]-other[None]).max(2)
    dist = np.maximum(diff, np.abs(prob[:, None]-alt[None]))
    for h, d in ((prob, dist), (alt, dist.T)):
        selected = h >= .05
        errors = d[selected].min(1)
        print(name, "car queries >= 0.05", len(errors), "max box or probability error",
              errors.max(initial=0))
        assert len(errors) > 0 and errors.max() <= .005


if __name__ == "__main__":
    for model in ("yolo", "df", "rf"):
        check(Path(sys.argv[1]), model)
