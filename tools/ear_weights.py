"""Development tool: folds Google's YAMNet weights (Apache-2.0) into the small file Flame Audio ships.
    python tools/ear_weights.py yamnet.h5 yamnet_class_map.csv src/flame_audio/data/ear.npz"""
import csv
import sys

import h5py
import numpy as np

STRIDES = [2, 1, 2, 1, 2, 1, 2, 1, 1, 1, 1, 1, 2, 1]


def main(h5, names, out):
    f, w = h5py.File(h5, "r"), {}

    def get(path):
        return f[path][()]

    def folded(layer, part, kernel):  # batch normalisation becomes part of the filter: y = conv(x) * g + b
        bn = f"{layer}/{part}/bn/{layer}/{part}/bn/"
        g = 1 / np.sqrt(get(bn + "moving_variance:0") + 1e-4)
        return kernel, g, get(bn + "beta:0") - get(bn + "moving_mean:0") * g

    for i in range(1, 15):
        n = f"layer{i}"
        if i == 1:
            k, g, b = folded(n, "conv", get(f"{n}/conv/{n}/conv/kernel:0"))
            w["c1"], w["c1b"] = k * g, b
            continue
        k, g, b = folded(n, "depthwise_conv", get(f"{n}/depthwise_conv/{n}/depthwise_conv/depthwise_kernel:0")[..., 0])
        w[f"d{i}"], w[f"d{i}b"] = k * g, b
        k, g, b = folded(n, "pointwise_conv", get(f"{n}/pointwise_conv/{n}/pointwise_conv/kernel:0")[0, 0])
        w[f"p{i}"], w[f"p{i}b"] = k * g, b
    w["out"], w["outb"] = get("logits/logits/kernel:0"), get("logits/logits/bias:0")
    w = {k: v.astype(np.float16) for k, v in w.items()}
    w["names"] = np.array([r["display_name"] for r in csv.DictReader(open(names, encoding="utf-8"))])
    np.savez_compressed(out, **w)


if __name__ == "__main__":
    main(*sys.argv[1:4])
