"""
S1/S2/S3: cross-validation optimism study.

Every number in results/*.csv is produced by this file. No external data beyond
scikit-learn's bundled loaders and seeded synthetic generators.

    py -3.11 code/cv_bias_study.py            # full run
    py -3.11 code/cv_bias_study.py --smoke    # 2 seeds, tiny grids, timing check
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)

FOLDS = 5
INNER_FOLDS = 3
REPEATS = 5
N_TEST = 20000


def model(C: float):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=C, max_iter=1000, solver="lbfgs"),
    )


def grid_values(G: int, lo: float = 1e-4, hi: float = 1e4) -> list[float]:
    if G == 1:
        return [1.0]
    return list(np.logspace(np.log10(lo), np.log10(hi), G))


def synthetic(n: int, d: int, n_informative: int, seed: int, class_sep: float = 1.0):
    from sklearn.datasets import make_classification

    X, y = make_classification(
        n_samples=n + N_TEST,
        n_features=d,
        n_informative=n_informative,
        n_redundant=0,
        n_repeated=0,
        class_sep=class_sep,
        flip_y=0.05,
        random_state=seed,
    )
    return X[:n], y[:n], X[n:], y[n:]


def null_data(n: int, d: int, seed: int):
    """Two classes drawn from the same distribution: the truth is 0.5."""
    rng = np.random.default_rng(seed)
    X = rng.standard_normal((n + N_TEST, d))
    y = rng.integers(0, 2, size=n + N_TEST)
    return X[:n], y[:n], X[n:], y[n:]


def cv_mean(C: float, X, y, cv) -> float:
    fold_scores = []
    for tr, te in cv.split(X, y):
        fold_scores.append(
            accuracy_score(y[te], model(C).fit(X[tr], y[tr]).predict(X[te]))
        )
    return float(np.mean(fold_scores))


def est_flat(X, y, grid, seed):
    cv = StratifiedKFold(FOLDS, shuffle=True, random_state=seed)
    scores = [cv_mean(C, X, y, cv) for C in grid]
    return float(max(scores)), int(FOLDS * len(grid))


def est_repeated(X, y, grid, seed, repeats=REPEATS):
    best = []
    fits = 0
    for r in range(repeats):
        cv = StratifiedKFold(FOLDS, shuffle=True, random_state=seed * 1000 + r)
        scores = [cv_mean(C, X, y, cv) for C in grid]
        fits += FOLDS * len(grid)
        best.append(max(scores))
    return float(np.mean(best)), fits


def est_nested(X, y, grid, seed):
    outer = StratifiedKFold(FOLDS, shuffle=True, random_state=seed)
    fits = 0
    scores = []
    for tr, te in outer.split(X, y):
        Xtr, ytr = X[tr], y[tr]
        inner = StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=seed + 7)
        inner_scores = [cv_mean(C, Xtr, ytr, inner) for C in grid]
        fits += INNER_FOLDS * len(grid)
        best_C = grid[int(np.argmax(inner_scores))]
        fit = model(best_C).fit(Xtr, ytr)
        fits += 1
        scores.append(accuracy_score(y[te], fit.predict(X[te])))
    return float(np.mean(scores)), fits


def est_holdout(X, y, grid, seed):
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=seed
    )
    cv = StratifiedKFold(FOLDS, shuffle=True, random_state=seed + 3)
    scores = [cv_mean(C, Xtr, ytr, cv) for C in grid]
    best_C = grid[int(np.argmax(scores))]
    fit = model(best_C).fit(Xtr, ytr)
    return float(accuracy_score(yte, fit.predict(Xte))), int(FOLDS * len(grid) + 1)


def truth(X, y, Xte, yte, grid, seed):
    """Performance of the algorithm (select C by 5-fold CV, refit on all of D)."""
    cv = StratifiedKFold(FOLDS, shuffle=True, random_state=seed)
    scores = [cv_mean(C, X, y, cv) for C in grid]
    best_C = grid[int(np.argmax(scores))]
    fit = model(best_C).fit(X, y)
    return float(accuracy_score(yte, fit.predict(Xte)))


PROTOCOLS = {
    "flat_cv": est_flat,
    "nested_cv": est_nested,
    "repeated_cv": est_repeated,
    "holdout": est_holdout,
}


def run_one(study: str, protocol: str, cfg: dict, seed: int) -> list[dict]:
    grid = grid_values(cfg["G"])
    if study == "s3_null":
        X, y, Xte, yte = null_data(cfg["n"], cfg["d"], seed)
    else:
        X, y, Xte, yte = synthetic(cfg["n"], cfg["d"], cfg["n_inf"], seed)

    k = int(cfg.get("repeats", REPEATS))
    t0 = time.perf_counter()
    if study == "s4_repeats":
        estimate, fits = est_repeated(X, y, grid, seed, repeats=k)
        protocol = "repeated_cv"
    else:
        estimate, fits = PROTOCOLS[protocol](X, y, grid, seed)
    seconds = time.perf_counter() - t0
    t_ref = truth(X, y, Xte, yte, grid, seed)

    return [
        {
            "run_id": f"{study}-{protocol}-G{cfg['G']}-n{cfg['n']}-d{cfg['d']}-k{k}-s{seed}",
            "study": study,
            "protocol": protocol,
            "grid_size": cfg["G"],
            "n": cfg["n"],
            "d": cfg["d"],
            "repeats": k,
            "n_informative": cfg.get("n_inf", 0),
            "seed": seed,
            "estimate": estimate,
            "truth": t_ref,
            "bias": estimate - t_ref,
            "model_fits": fits,
            "seconds": seconds,
        }
    ]


def build_tasks(smoke: bool):
    seeds = 3 if smoke else 20
    if smoke:
        s1_grids = [1, 20]
        s2_ns = [100, 300]
        s3 = {"G": 20, "n": 100, "d": 200}
        s4_k = [1, 5]
    else:
        s1_grids = [1, 5, 20, 100]
        s2_ns = [100, 300, 1000, 3000]
        s3 = {"G": 50, "n": 100, "d": 500}
        s4_k = [1, 2, 5, 10]

    tasks = []
    for G in s1_grids:
        cfg = {"G": G, "n": 100, "d": 200, "n_inf": 4}
        for p in PROTOCOLS:
            for s in range(seeds):
                tasks.append(("s1_grid", p, cfg, s))
    for n in s2_ns:
        cfg = {"G": 20, "n": n, "d": 200, "n_inf": 4}
        for p in PROTOCOLS:
            for s in range(seeds):
                tasks.append(("s2_n", p, cfg, s))
    for p in PROTOCOLS:
        for s in range(seeds):
            tasks.append(("s3_null", p, s3, s))
    for k in s4_k:
        cfg = {"G": 20, "n": 100, "d": 200, "n_inf": 4, "repeats": k}
        for s in range(seeds):
            tasks.append(("s4_repeats", "repeated_cv", cfg, s))
    return tasks


def summarise(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["gt05"] = (df["bias"] > 0.05).astype(float)
    df["gt10"] = (df["bias"] > 0.10).astype(float)
    df["sq_bias"] = np.square(df["bias"])
    g = df.groupby(["study", "protocol", "grid_size", "n", "d", "repeats"], as_index=False)
    out = g.agg(
        seeds=("seed", "nunique"),
        mean_estimate=("estimate", "mean"),
        mean_truth=("truth", "mean"),
        mean_bias=("bias", "mean"),
        sd_bias=("bias", "std"),
        max_bias=("bias", "max"),
        min_bias=("bias", "min"),
        rmse_bias=("sq_bias", lambda s: float(np.sqrt(s.mean()))),
        frac_bias_gt_0p05=("gt05", "mean"),
        frac_bias_gt_0p10=("gt10", "mean"),
        mean_fits=("model_fits", "mean"),
        total_seconds=("seconds", "sum"),
    )
    out["config"] = [
        f"{r.study}_{r.protocol}_G{r.grid_size}_n{r.n}_k{r.repeats}" for r in out.itertuples()
    ]
    return out.round(6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()

    tasks = build_tasks(args.smoke)
    t0 = time.perf_counter()
    rows = Parallel(n_jobs=args.jobs, verbose=0)(
        delayed(run_one)(*t) for t in tasks
    )
    flat = [r for chunk in rows for r in chunk]
    df = pd.DataFrame(flat)
    df["config"] = df["run_id"]
    wall = time.perf_counter() - t0

    suffix = "_smoke" if args.smoke else ""
    df.to_csv(OUT / f"raw{suffix}.csv", index=False)
    summary = summarise(df)
    summary.to_csv(OUT / f"summary{suffix}.csv", index=False)

    meta = {
        "script": "code/cv_bias_study.py",
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scikit_learn": sklearn.__version__,
        "platform": platform.platform(),
        "folds": FOLDS,
        "inner_folds": INNER_FOLDS,
        "repeats": REPEATS,
        "n_test": N_TEST,
        "smoke": args.smoke,
        "tasks": len(tasks),
        "rows": len(df),
        "total_model_fits": int(df["model_fits"].sum()),
        "wall_seconds": round(wall, 1),
    }
    (OUT / f"run_meta{suffix}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
