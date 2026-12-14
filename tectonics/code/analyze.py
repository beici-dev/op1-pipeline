"""从 results/table_*.csv 与 raw_s3.csv 计算派生统计量，写入 results/stats.csv。

stats.csv 的每一行都有唯一的 config，供 claimforge scan 生成 `stats.<config>.<column>` 槽位。
所有派生数字（斜率、比值、守恒检查）只在这里算，不在稿件里手算。

另外：table_s3.csv 里的 Ropen_low 方案没有完成任何旋回（阀门开启后不再闭合），
本脚本把该行拆到 results/open_regime.csv（单行表），并把 table_s3.csv 只保留有旋回的方案。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"

s1 = pd.read_csv(RES / "table_s1.csv")
s2 = pd.read_csv(RES / "table_s2.csv").set_index("config")
s3 = pd.read_csv(RES / "table_s3.csv").set_index("config")
grid = pd.read_csv(RES / "table_grid.csv").set_index("config")
flow = pd.read_csv(RES / "table_flow.csv").set_index("config")
raw3 = pd.read_csv(RES / "raw_s3.csv")

W_M = 14000.0   # 与 valve_study.py 中 W_DEF 一致；也在 run_meta.json:W_m 里

# ---- 把没有旋回的 Ropen_low 拆到单行表 open_regime.csv ----------------------
if "Ropen_low" in s3.index:
    row = s3.loc["Ropen_low"]
    pd.DataFrame([dict(
        R_open=float(row["R_open"]), q0_mmyr=float(row["q0_mmyr"]),
        cycles_completed=int(row["n_cycles"]), steps=int(row["steps"]),
        t_end_yr=float(row["t_end_yr"]),
        p_flow_mpa=float(flow.loc["R100", "p_flow_mpa"]),
    )]).to_csv(RES / "open_regime.csv", index=False)
    s3 = s3.drop(index="Ropen_low")
    s3.to_csv(RES / "table_s3.csv")
    raw3 = raw3[raw3["scenario"] != "Ropen_low"].copy()

open_regime = pd.read_csv(RES / "open_regime.csv").iloc[0]

rows = []


def add(config, quantity, estimate, ci95_lo=None, ci95_hi=None, r2=None, p=None, n=None, note=""):
    rows.append(dict(config=config, quantity=quantity, estimate=float(estimate),
                     ci95_lo=ci95_lo, ci95_hi=ci95_hi, r2=r2, p=p, n=n, note=note))


def ols(x, y):
    r = st.linregress(x, y)
    n = len(x)
    if n > 2:
        tc = float(st.t.ppf(0.975, n - 2))
        lo, hi = r.slope - tc * r.stderr, r.slope + tc * r.stderr
    else:
        lo = hi = None
    return dict(estimate=r.slope, ci95_lo=lo, ci95_hi=hi, r2=r.rvalue ** 2, p=r.pvalue, n=n)


# ---- S1: logit(F) ~ log10(R) at dip 60 -------------------------------------
d = s1[s1["dip_deg"] == 60.0].sort_values("R")
x = np.log10(d["R"].to_numpy())
y = np.log(d["F_surf"].to_numpy() / (1.0 - d["F_surf"].to_numpy()))
add("s1_logit_slope_dip60", "logit(F) vs log10(R) slope per decade", note="dip=60, R=10..10000",
    **ols(x, y))

# ---- S1: 与平行通道解析估计的差 ---------------------------------------------
th = np.deg2rad(s1["dip_deg"].to_numpy())
q = s1["R"].to_numpy() * (s1["width_m"].to_numpy() / W_M) * np.sin(th)
f_an = q / (1.0 + q)
diff = np.abs(s1["F_surf"].to_numpy() - f_an)
add("s1_parallel_channel", "mean |F_num - F_parallel_channel|", float(diff.mean()),
    n=len(diff), note="analytic F = q/(1+q), q = R (w/W) sin(dip)")
add("s1_parallel_channel_max", "max |F_num - F_parallel_channel|", float(diff.max()), n=len(diff))

# ---- S1: 稳态守恒检查 --------------------------------------------------------
add("s1_conservation", "max |F_surf - F_base| over 20 steady runs",
    float(np.abs(s1["F_surf"] - s1["F_base"]).max()), n=len(s1))
add("s1_mass_balance", "max relative mass-balance error",
    float(s1["mass_balance_err"].max()), n=len(s1))

# ---- S1: 倾角效应（同一 R 下 90 度 / 30 度） --------------------------------
for R in (10, 100, 1000, 10000):
    a = float(s1[(s1["R"] == R) & (s1["dip_deg"] == 30.0)]["F_surf"].iloc[0])
    b = float(s1[(s1["R"] == R) & (s1["dip_deg"] == 90.0)]["F_surf"].iloc[0])
    add(f"s1_dip_ratio_R{R}", "F(90 deg)/F(30 deg)", b / a, note=f"R={R}")

# ---- S2: 几何对照 ------------------------------------------------------------
mid_thr = float(s2.loc["through_w300", "F_mid"])
add("s2_lens_mid_gain", "F_mid(dilational_lens) / F_mid(through_w300)",
    float(s2.loc["dilational_lens", "F_mid"]) / mid_thr)
add("s2_width_gain_1000_vs_300", "F_surf(through_w1000) / F_surf(through_w300)",
    float(s2.loc["through_w1000", "F_surf"]) / float(s2.loc["through_w300", "F_surf"]))
add("s2_width_gain_100_vs_300", "F_surf(through_w100) / F_surf(through_w300)",
    float(s2.loc["through_w100", "F_surf"]) / float(s2.loc["through_w300", "F_surf"]))
add("s2_blind_peak_ratio_2000", "q_peak(blind_tip2000) / q_peak(through_w300)",
    float(s2.loc["blind_tip2000", "q_peak_mmyr"]) / float(s2.loc["through_w300", "q_peak_mmyr"]))
add("s2_blind_peak_ratio_4000", "q_peak(blind_tip4000) / q_peak(through_w300)",
    float(s2.loc["blind_tip4000", "q_peak_mmyr"]) / float(s2.loc["through_w300", "q_peak_mmyr"]))
add("s2_lens_peak_ratio", "q_peak(dilational_lens) / q_peak(through_w300)",
    float(s2.loc["dilational_lens", "q_peak_mmyr"]) / float(s2.loc["through_w300", "q_peak_mmyr"]))

# ---- 网格收敛 ---------------------------------------------------------------
F100 = float(grid.loc["h100", "F"]); F50 = float(grid.loc["h50", "F"]); F25 = float(grid.loc["h25", "F"])
add("grid_rel_h25_vs_h100", "(F(h25) - F(h100)) / F(h100)", (F25 - F100) / F100, note="R=100, dip=60")
add("grid_rel_h25_vs_h50", "(F(h25) - F(h50)) / F(h50)", (F25 - F50) / F50)
add("grid_peak_h25_vs_h100", "(q_peak(h25) - q_peak(h100)) / q_peak(h100)",
    (float(grid.loc["h25", "q_peak_mmyr"]) - float(grid.loc["h100", "q_peak_mmyr"]))
    / float(grid.loc["h100", "q_peak_mmyr"]))

# ---- S3: 标度与对照 ---------------------------------------------------------
def scaling(xcol, ycol, keys):
    xs = np.log10(s3.loc[keys, xcol].to_numpy(dtype=float))
    ys = np.log10(s3.loc[keys, ycol].to_numpy(dtype=float))
    return ols(xs, ys)

add("s3_period_vs_Ss", "slope d log10(period) / d log10(S_s)", note="Ss_low, base, Ss_high",
    **scaling("S_s", "period_mean_yr", ["Ss_low", "base", "Ss_high"]))
add("s3_vol_vs_Ss", "slope d log10(event_vol) / d log10(S_s)", note="Ss_low, base, Ss_high",
    **scaling("S_s", "event_vol_mean_m3_per_m", ["Ss_low", "base", "Ss_high"]))
for k, tag in (("Ropen_high", "Ropen_high_over_base"), ("q0_low", "q0_low_over_base"),
               ("q0_high", "q0_high_over_base"), ("Ss_low", "Ss_low_over_base"),
               ("Ss_high", "Ss_high_over_base")):
    for col in ("period_mean_yr", "open_dur_mean_yr", "event_vol_mean_m3_per_m",
                "peak_flux_mean_mmyr"):
        add(f"s3_{tag}_{col.split('_mean')[0]}",
            f"{col}({k}) / {col}(base)",
            float(s3.loc[k, col]) / float(s3.loc["base", col]), note=f"{k} vs base")
add("s3_base_open_frac", "open_dur/period (base)",
    float(s3.loc["base", "open_dur_mean_yr"]) / float(s3.loc["base", "period_mean_yr"]))

# ---- 开启期持续导通的稳态超压：循环存在的条件 --------------------------------
p100 = float(flow.loc["R100", "p_flow_mpa"]); p300 = float(flow.loc["R300", "p_flow_mpa"])
slope_flow = np.log(p300 / p100) / np.log(300.0 / 100.0)
Rcrit = 100.0 * (5.0 / p100) ** (1.0 / slope_flow)
add("s3_Rcrit_open", "R_open at which steady flowing overpressure equals p_close (5 MPa)",
    Rcrit, note="log-log interpolation between R=100 and R=300")

# ---- S3: 总时间步数（含未完成旋回的 Ropen_low 方案） ------------------------
add("s3_total_steps", "total implicit time steps integrated in S3",
    float(s3["steps"].sum()) + float(open_regime["steps"]), note="6 cyclic schemes + Ropen_low")
add("s3_wall_seconds_sum", "sum of wall_seconds over the 6 cyclic schemes",
    float(s3["wall_seconds"].sum()))

# ---- S3: 基线旋回的残差漂移（第 19 与第 26 旋回） ----------------------------
b = raw3[raw3["scenario"] == "base"].set_index("cycle")
p19, p26 = float(b.loc[19, "period_yr"]), float(b.loc[26, "period_yr"])
v19, v26 = float(b.loc[19, "event_vol_m3_per_m"]), float(b.loc[26, "event_vol_m3_per_m"])
add("s3_base_period_drift", "(period(26) - period(19)) / period(19)", (p26 - p19) / p19)
add("s3_base_vol_drift", "(vol(26) - vol(19)) / vol(19)", (v26 - v19) / v19)

out = pd.DataFrame(rows)
out.to_csv(RES / "stats.csv", index=False)
print(out[["config", "estimate", "ci95_lo", "ci95_hi", "r2", "p", "n"]].to_string(index=False))
