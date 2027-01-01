"""Retarget the existing YOLO11m raw-head ONNX export to a 16:9 image at 640."""
import sys

import onnx
from onnx import numpy_helper


def resize(src, dst):
    model = onnx.load(src)
    graph = model.graph
    shape = graph.input[0].type.tensor_type.shape.dim
    assert [x.dim_value for x in shape] == [1, 3, 416, 640]
    shape[2].dim_value = 384
    del graph.value_info[:]
    patches = 0
    for item in graph.initializer:
        if "/attn/Constant" in item.name:
            shape = numpy_helper.to_array(item).copy()
            if shape.tolist() == [1, 4, 128, 260]:
                shape[3] = 240
            elif shape.tolist() == [1, 256, 13, 20]:
                shape[2] = 12
            else:
                continue
            item.CopyFrom(numpy_helper.from_array(shape, item.name))
            patches += 1
    assert patches == 2
    for out in graph.output:
        assert out.type.tensor_type.shape.dim[2].dim_value == 5460
        out.type.tensor_type.shape.dim[2].dim_value = 5040
    onnx.checker.check_model(model, full_check=True)
    onnx.save(model, dst)


if __name__ == "__main__":
    resize(*sys.argv[1:])
