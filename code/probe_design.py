"""Design probe: pick the regime where selection bias is measurable, once, before the full run."""
import numpy as np
from joblib import Parallel, delayed

import cv_bias_study as S


def probe(tag, maker, G, seeds, protocols=("flat_cv", "nested_cv")):
    grid = S.grid_values(G)
    out = {}
    for p in protocols:
        biases = []
        for s in range(seeds):
            X, y, Xte, yte = maker(s)
            est, _ = S.PROTOCOLS[p](X, y, grid, s)
            tr = S.truth(X, y, Xte, yte, grid, s)
            biases.append(est - tr)
        out[p] = (float(np.mean(biases)), float(np.std(biases)))
    print(f"{tag:38s} G={G:4d} " + "  ".join(f"{p}={v[0]:+.3f}(sd {v[1]:.3f})" for p, v in out.items()))


if __name__ == "__main__":
    seeds = 6
    for G in (1, 20, 100):
        probe(
            "synthetic n=100 d=200 n_inf=4",
            lambda s: S.synthetic(100, 200, 4, s),
            G,
            seeds,
        )
    for G in (20, 100):
        probe(
            "synthetic n=100 d=200 sep=0.6",
            lambda s: S.synthetic(100, 200, 4, s, class_sep=0.6),
            G,
            seeds,
        )
    for G in (20, 100):
        probe(
            "null n=100 d=500",
            lambda s: S.null_data(100, 500, s),
            G,
            seeds,
        )
    for G in (20, 100):
        probe(
            "synthetic n=1000 d=20 n_inf=4",
            lambda s: S.synthetic(1000, 20, 4, s),
            G,
            seeds,
        )
