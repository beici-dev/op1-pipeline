"""Analysis on results/raw.csv: paired comparisons, CIs, and the bias-vs-grid slope.

Writes results/stats.csv and results/table_*.csv. Every inferential number in the
paper comes from these files.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"

raw = pd.read_csv(RES / "raw.csv")
if "config" not in raw.columns:
    raw["config"] = raw["run_id"]
    raw.to_csv(RES / "raw.csv", index=False)


def sel(study, protocol=None, **kw):
    d = raw[raw["study"] == study]
    if protocol:
        d = d[d["protocol"] == protocol]
    for k, v in kw.items():
        d = d[d[k] == v]
    return d.sort_values("seed")


def paired(a: pd.DataFrame, b: pd.DataFrame, col: str = "bias"):
    merged = a.merge(b, on="seed", suffixes=("_a", "_b"))
    diff = merged[f"{col}_a"] - merged[f"{col}_b"]
    n = len(diff)
    mean = float(diff.mean())
    sd = float(diff.std(ddof=1))
    se = sd / math.sqrt(n)
    tcrit = float(st.t.ppf(0.975, n - 1))
    t_stat, p_val = st.ttest_rel(merged[f"{col}_a"], merged[f"{col}_b"])
    return {
        "n_pairs": n,
        "mean_diff": mean,
        "sd_diff": sd,
        "se_diff": se,
        "ci95_lo": mean - tcrit * se,
        "ci95_hi": mean + tcrit * se,
        "t": float(t_stat),
        "p": float(p_val),
    }


def one_sample(d: pd.DataFrame, col: str = "bias"):
    x = d[col].to_numpy()
    n = len(x)
    mean = float(x.mean())
    sd = float(x.std(ddof=1))
    se = sd / math.sqrt(n)
    tcrit = float(st.t.ppf(0.975, n - 1))
    t_stat, p_val = st.ttest_1samp(x, 0.0)
    return {
        "n_pairs": n,
        "mean_diff": mean,
        "sd_diff": sd,
        "se_diff": se,
        "ci95_lo": mean - tcrit * se,
        "ci95_hi": mean + tcrit * se,
        "t": float(t_stat),
        "p": float(p_val),
    }


rows = []


def add(name, label, res):
    rows.append({"config": name, "comparison": label, **res})


# --- S1: flat vs nested as the grid grows -------------------------------------
for G in (1, 5, 20, 100):
    d = sel("s1_grid", "flat_cv", grid_size=G)
    add(f"s1_flat_G{G}", "flat bias vs zero (one-sample t)", one_sample(d))
for G in (1, 5, 20, 100):
    d = sel("s1_grid", "nested_cv", grid_size=G)
    add(f"s1_nested_G{G}", "nested bias vs zero (one-sample t)", one_sample(d))

add(
    "s1_G100_flat_minus_nested",
    "flat minus nested bias, paired by seed",
    paired(sel("s1_grid", "flat_cv", grid_size=100), sel("s1_grid", "nested_cv", grid_size=100)),
)
add(
    "s1_G100_flat_minus_repeated",
    "flat minus 5x5 repeated bias, paired by seed",
    paired(sel("s1_grid", "flat_cv", grid_size=100), sel("s1_grid", "repeated_cv", grid_size=100)),
)
add(
    "s1_truth_G100_minus_G1",
    "true accuracy with G=100 minus G=1, paired by seed",
    paired(sel("s1_grid", "flat_cv", grid_size=100), sel("s1_grid", "flat_cv", grid_size=1), col="truth"),
)

# --- slope of bias on log2(G) for flat and repeated ---------------------------
for protocol in ("flat_cv", "repeated_cv", "nested_cv"):
    d = sel("s1_grid", protocol)
    x = np.log2(d["grid_size"].to_numpy(dtype=float))
    y = d["bias"].to_numpy()
    X = np.column_stack([np.ones_like(x), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(y) - 2
    s2 = float(resid @ resid / dof)
    cov = s2 * np.linalg.inv(X.T @ X)
    se = float(math.sqrt(cov[1, 1]))
    t_stat = float(beta[1] / se)
    p_val = float(2 * st.t.sf(abs(t_stat), dof))
    add(
        f"s1_slope_{protocol}",
        "OLS slope of bias on log2(grid size), per doubling",
        {
            "n_pairs": len(y),
            "mean_diff": float(beta[1]),
            "sd_diff": float(math.sqrt(s2)),
            "se_diff": se,
            "ci95_lo": float(beta[1] - st.t.ppf(0.975, dof) * se),
            "ci95_hi": float(beta[1] + st.t.ppf(0.975, dof) * se),
            "t": t_stat,
            "p": p_val,
        },
    )

# --- S2: bias against sample size -------------------------------------------
for n in (100, 300, 1000, 3000):
    for protocol in ("flat_cv", "nested_cv", "holdout", "repeated_cv"):
        d = sel("s2_n", protocol, n=n)
        add(f"s2_n{n}_{protocol}", f"{protocol} bias vs zero at n={n}", one_sample(d))

# --- S3: null data -----------------------------------------------------------
for protocol in ("flat_cv", "nested_cv", "holdout", "repeated_cv"):
    d = sel("s3_null", protocol)
    add(f"s3_null_{protocol}", "null-data bias vs zero (one-sample t)", one_sample(d))
    merged_truth = d["truth"].mean()
    add(
        f"s3_null_{protocol}_excess",
        f"mean estimate minus 0.5 (truth={merged_truth:.4f})",
        {
            "n_pairs": len(d),
            "mean_diff": float(d["estimate"].mean() - 0.5),
            "sd_diff": float(d["estimate"].std(ddof=1)),
            "se_diff": float(d["estimate"].std(ddof=1) / math.sqrt(len(d))),
            "ci95_lo": float("nan"),
            "ci95_hi": float("nan"),
            "t": float("nan"),
            "p": float("nan"),
        },
    )

# --- S4: repeats -------------------------------------------------------------
for k in (1, 2, 5, 10):
    d = sel("s4_repeats", repeats=k)
    add(f"s4_k{k}", f"repeated_cv bias vs zero at k={k}", one_sample(d))
add(
    "s4_k10_minus_k1",
    "bias at k=10 minus k=1, paired by seed",
    paired(sel("s4_repeats", repeats=10), sel("s4_repeats", repeats=1)),
)

stats_df = pd.DataFrame(rows)
for col in stats_df.columns:
    if col not in ("config", "comparison", "p"):
        stats_df[col] = stats_df[col].astype(float).round(8)
stats_df["p"] = stats_df["p"].astype(float)
stats_df.to_csv(RES / "stats.csv", index=False, float_format="%.10g")

# --- paper tables ------------------------------------------------------------
def table(study, name):
    d = raw[raw["study"] == study]
    g = d.groupby(["protocol", "grid_size", "n", "repeats"], as_index=False).agg(
        mean_estimate=("estimate", "mean"),
        mean_truth=("truth", "mean"),
        mean_bias=("bias", "mean"),
        sd_bias=("bias", "std"),
        max_bias=("bias", "max"),
        min_bias=("bias", "min"),
        frac_gt_05=("bias", lambda s: float((s > 0.05).mean())),
        mean_fits=("model_fits", "mean"),
        seconds=("seconds", "sum"),
    )
    g["config"] = [
        f"{r.protocol}_G{r.grid_size}_n{r.n}_k{r.repeats}" for r in g.itertuples()
    ]
    g = g.round(6)
    g.to_csv(RES / f"table_{name}.csv", index=False)
    return g


t1 = table("s1_grid", "grid")
t2 = table("s2_n", "n")
t3 = table("s3_null", "null")
t4 = table("s4_repeats", "repeats")

print(stats_df.to_string(index=False))
print()
print("tables:", len(t1), len(t2), len(t3), len(t4), "rows")
print(json.dumps({"stats_rows": len(stats_df)}, indent=2))
