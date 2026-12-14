"""断裂控矿流体汇聚与断层阀循环的二维 Darcy 数值实验（构造作用与成矿 课程论文）

三个子研究：
  S1  稳态：渗透率反差 R  x  断裂倾角 dip  -> 汇聚指标
  S2  稳态：断裂几何（宽度、盲断层、扩容透镜体）
  S3  瞬态：断层阀循环（封闭聚压 -> 开启排泄 -> 再封闭）

所有进入论文的数字都由本脚本与 analyze.py 写入 results/。
模型是单相、不可压缩、等温的 Darcy 流；不包含温度、盐度、化学反应与应力耦合，
这一点在论文的「模型局限」里写明。

用法:
  py -3.11 code/valve_study.py --probe s3      # 快速查看瞬态循环
  py -3.11 code/valve_study.py                 # 全量运行 -> results/raw_*.csv, run_meta.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import scipy
import scipy.sparse as sp
import scipy.sparse.linalg as spla

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"

MU = 2.0e-4          # 流体黏度 Pa s（约 200 C 盐水）
K_BG = 1.0e-18       # 围岩渗透率 m^2
SEC_YR = 365.25 * 86400.0
MMYR = 1000.0 * SEC_YR      # m/s -> mm/yr
MPA = 1.0e6

W_DEF, D_DEF, H_DEF = 14000.0, 8000.0, 100.0


# --------------------------------------------------------------------------- grid
def make_grid(W=W_DEF, D=D_DEF, h=H_DEF):
    nx = int(round(W / h))
    nz = int(round(D / h))
    xc = (np.arange(nx) + 0.5) * h
    zc = (np.arange(nz) + 0.5) * h
    X, Z = np.meshgrid(xc, zc)          # (nz, nx)
    return dict(W=W, D=D, h=h, nx=nx, nz=nz, X=X, Z=Z)


def fault_mask(g, dip=60.0, width=300.0, tip=0.0, jog=None):
    """倾角 dip 的断裂带穿过模型中心 (W/2, D/2)；tip 为断裂尖端深度；jog=(a, b) 为扩容椭球半轴。"""
    th = np.deg2rad(dip)
    x_line = g["W"] / 2.0 + (g["Z"] - g["D"] / 2.0) / np.tan(th)
    d = np.abs(g["X"] - x_line) * np.sin(th)
    m = (d <= width / 2.0) & (g["Z"] >= tip)
    if jog is not None:
        a, b = jog
        m = m | (((g["X"] - g["W"] / 2.0) / a) ** 2 + ((g["Z"] - g["D"] / 2.0) / b) ** 2 <= 1.0)
    return m


def harm(a, b):
    return 2.0 * a * b / (a + b)


def _assemble(g, k, extra_diag=None):
    """有限体积（单元中心）组装 L（+ 可选存储项）；顶部 p'=0，两侧无流。"""
    nz, nx, h = g["nz"], g["nx"], g["h"]
    N = nx * nz
    idx = np.arange(N).reshape(nz, nx)
    rows, cols, vals = [], [], []
    diag = np.zeros((nz, nx))
    kh = harm(k[:, :-1], k[:, 1:]) / MU
    rows += [idx[:, :-1].ravel(), idx[:, 1:].ravel()]
    cols += [idx[:, 1:].ravel(), idx[:, :-1].ravel()]
    vals += [-kh.ravel(), -kh.ravel()]
    diag[:, :-1] += kh
    diag[:, 1:] += kh
    kv = harm(k[:-1, :], k[1:, :]) / MU
    rows += [idx[:-1, :].ravel(), idx[1:, :].ravel()]
    cols += [idx[1:, :].ravel(), idx[:-1, :].ravel()]
    vals += [-kv.ravel(), -kv.ravel()]
    diag[:-1, :] += kv
    diag[1:, :] += kv
    diag[0, :] += 2.0 * k[0, :] / MU          # 顶部 Dirichlet 0（半单元）
    if extra_diag is not None:
        diag += extra_diag
    rows.append(idx.ravel())
    cols.append(idx.ravel())
    vals.append(diag.ravel())
    A = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(N, N)).tocsr()
    return A, idx


# --------------------------------------------------------------------------- steady
def solve_steady(g, m, R=100.0, dP=20.0 * MPA, k_bg=K_BG):
    k = np.full(m.shape, k_bg)
    k[m] = R * k_bg
    A, idx = _assemble(g, k)
    Tbot = 2.0 * k[-1, :] / MU
    diag_add = np.zeros(m.shape)
    diag_add[-1, :] = Tbot
    # rebuild with bottom Dirichlet: cheap to add on diagonal
    A = A + sp.diags(diag_add.ravel(), format="csr")
    rhs = np.zeros(m.shape)
    rhs[-1, :] = Tbot * dP
    p = spla.spsolve(A.tocsc(), rhs.ravel()).reshape(m.shape)
    return p, k


def steady_obs(g, p, k, m, dP=20.0 * MPA):
    h, nz, nx = g["h"], g["nz"], g["nx"]
    q_top = (k[0, :] / MU) * p[0, :] / (h / 2.0)         # m/s, 向上为正
    Qtot = q_top.sum() * h                                # m^2/s
    q_in = (k[-1, :] / MU) * (dP - p[-1, :]) / (h / 2.0)
    Qbot = q_in.sum() * h
    F_surf = float(q_top[m[0, :]].sum() * h / Qtot) if m[0, :].any() else 0.0
    w_out = float(m[0, :].sum() * h)
    E_surf = F_surf / (w_out / g["W"]) if w_out > 0 else 0.0
    F_base = float(q_in[m[-1, :]].sum() / q_in.sum())
    jm = nz // 2
    Qmid = (harm(k[jm - 1, :], k[jm, :]) / MU) * (p[jm, :] - p[jm - 1, :])
    inmid = m[jm - 1, :] | m[jm, :]
    F_mid = float(Qmid[inmid].sum() / Qmid.sum())
    w_mid = float((m[jm - 1, :] | m[jm, :]).sum() * h)
    E_mid = F_mid / (w_mid / g["W"])
    qs = np.sort(q_top)[::-1]
    cum = np.cumsum(qs) / qs.sum()
    W50 = float((np.searchsorted(cum, 0.5) + 1) * h / 1000.0)
    return dict(
        q_avg_mmyr=Qtot / g["W"] * MMYR,
        q_peak_mmyr=q_top.max() * MMYR,
        F_surf=F_surf, E_surf=E_surf, F_mid=F_mid, E_mid=E_mid,
        F_base=F_base, W50_km=W50,
        mass_balance_err=abs(Qbot - Qtot) / Qtot,
    )


# --------------------------------------------------------------------------- transient
def _transient_lu(g, k, dt_yr, S_s, q0, k_bg=K_BG):
    h = g["h"]
    cap = S_s * h * h / (dt_yr * SEC_YR)
    A, idx = _assemble(g, k, extra_diag=cap)
    src = np.zeros((g["nz"], g["nx"]))
    src[-1, :] = q0 * h
    return spla.splu(A.tocsc()), cap, src.ravel()


def _surface_flux(g, p, k):
    q = (k[0, :] / MU) * p[0, :] / (g["h"] / 2.0)
    return q


def run_valve(g, *, S_s=1.0e-10, R_open=1000.0, R_seal=0.01, q0_mmyr=0.5, p_fail=15.0,
              p_close=5.0, dip=60.0, width=300.0, cycles=5, dt_seal=1.0, dt_open=0.05,
              monitor_depth=1000.0, k_bg=K_BG, max_steps=400000, t_cap_yr=5.0e6,
              p_init="zero"):
    q0 = q0_mmyr / MMYR
    m = fault_mask(g, dip=dip, width=width)
    k_seal = np.full(m.shape, k_bg); k_seal[m] = R_seal * k_bg
    k_open = np.full(m.shape, k_bg); k_open[m] = R_open * k_bg
    lu_s, cap_s, src_s = _transient_lu(g, k_seal, dt_seal, S_s, q0, k_bg)
    lu_o, cap_o, src_o = _transient_lu(g, k_open, dt_open, S_s, q0, k_bg)
    mon = (m & (g["Z"] >= g["D"] - monitor_depth)).ravel()
    out_m = m[0, :]
    if p_init == "linear":
        # 线性初始超压：底界 = p_fail，顶界 = 0；相当于把「已充注」的储库作为初值
        P0 = p_fail * 1.0e6 * (g["D"] - g["Z"]) / g["D"]
    else:
        P0 = np.zeros((g["nz"], g["nx"]))
    p = P0.ravel().copy()
    t = 0.0
    state = "sealed"
    t_open0 = None
    p_peak = None
    vol_acc = 0.0
    flux_peak = 0.0
    ev = []
    events = []
    steps = 0
    while len(ev) < cycles and steps < max_steps and t < t_cap_yr:
        steps += 1
        if state == "sealed":
            p = lu_s.solve(cap_s * p + src_s)
            t += dt_seal
            pv = float(p[mon].mean())
            if pv >= p_fail * MPA:
                state = "open"
                t_open0 = t
                p_peak = pv
                vol_acc = 0.0
                flux_peak = 0.0
        else:
            p = lu_o.solve(cap_o * p + src_o)
            t += dt_open
            P = p.reshape(g["nz"], g["nx"])
            qtop = _surface_flux(g, P, k_open)
            flux = float(qtop[out_m].sum() * g["h"])        # m^2/s
            vol_acc += flux * dt_open * SEC_YR
            flux_peak = max(flux_peak, float(qtop.max() * MMYR))
            pv = float(p[mon].mean())
            if pv <= p_close * MPA:
                state = "sealed"
                events.append((t_open0, t, p_peak, vol_acc, flux_peak, t - t_open0))
                ev.append(events[-1])
    cycles_rows = []
    for i, (t0, t1, pp, vol, fp, od) in enumerate(events):
        period = (t0 - events[i - 1][0]) if i > 0 else None
        cycles_rows.append(dict(cycle=i + 1, t_open_yr=t0, period_yr=period, open_dur_yr=od,
                                p_peak_MPa=pp / MPA, event_vol_m3_per_m=vol,
                                peak_flux_mmyr=fp))
    return cycles_rows, steps, t


# --------------------------------------------------------------------------- CSV helper
def _write_csv(path: Path, rows: list[dict], fields: list[str]):
    import csv
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


# --------------------------------------------------------------------------- main
S1_R = (10.0, 100.0, 1000.0, 10000.0)
S1_DIP = (30.0, 45.0, 60.0, 75.0, 90.0)

S2 = [
    # name, kwargs to fault_mask, R
    ("homogeneous", dict(width=300.0), 1.0),
    ("through_w100", dict(width=100.0), 100.0),
    ("through_w300", dict(width=300.0), 100.0),
    ("through_w1000", dict(width=1000.0), 100.0),
    ("blind_tip2000", dict(width=300.0, tip=2000.0), 100.0),
    ("blind_tip4000", dict(width=300.0, tip=4000.0), 100.0),
    ("dilational_lens", dict(width=300.0, jog=(1500.0, 750.0)), 100.0),
]

S3_SCEN = [
    # name, kwargs overrides
    ("base", dict()),
    ("Ss_low", dict(S_s=3.0e-11)),
    ("Ss_high", dict(S_s=3.0e-10)),
    ("Ropen_low", dict(R_open=100.0)),
    ("Ropen_high", dict(R_open=10000.0)),
    ("q0_low", dict(q0_mmyr=0.25)),
    ("q0_high", dict(q0_mmyr=1.0)),
]
S3_CYCLES = 26
S3_SUMMARY_FROM = 19          # 后 8 个旋回用于统计（前 18 个视为起振与趋近）

# 开启期持续导通（定流量底界）时的稳态超压检查：判断 R_open=100 为何不产生旋回
FLOW_R = (100.0, 300.0, 1000.0, 10000.0)


def run_flow(g):
    h = g["h"]
    q0 = 0.5 / MMYR
    m = fault_mask(g, dip=60.0, width=300.0)
    mon = (m & (g["Z"] >= g["D"] - 1000.0)).ravel()
    rows = []
    for R in FLOW_R:
        k = np.full(m.shape, K_BG)
        k[m] = R * K_BG
        A, idx = _assemble(g, k)
        rhs = np.zeros(m.shape)
        rhs[-1, :] = q0 * h
        p = spla.spsolve(A.tocsc(), rhs.ravel())
        rows.append(dict(config=f"R{int(R)}", R=R, p_flow_mpa=float(p[mon].mean() / MPA)))
    return rows


def run_s1(g):
    rows = []
    for R in S1_R:
        for dip in S1_DIP:
            cfg = f"R{int(R)}_dip{int(dip)}"
            m = fault_mask(g, dip=dip, width=300.0)
            p, k = solve_steady(g, m, R=R)
            o = steady_obs(g, p, k, m)
            rows.append(dict(config=cfg, R=R, dip_deg=dip, width_m=300.0, **o))
    return rows


def run_s2(g):
    rows = []
    for name, kw, R in S2:
        m = fault_mask(g, dip=60.0, **kw)
        p, k = solve_steady(g, m, R=R)
        o = steady_obs(g, p, k, m)
        tip = float(kw.get("tip", 0.0))
        jog = kw.get("jog", (0.0, 0.0))
        row = dict(config=name, width_m=kw.get("width", 300.0), tip_m=tip,
                   jog_a_m=jog[0], jog_b_m=jog[1], R=R, **o)
        if tip > 0:                      # 盲断层：无地表露头
            row["F_surf"] = None
            row["E_surf"] = None
        rows.append(row)
    return rows


def run_gridcheck():
    rows = []
    for h in (100.0, 50.0, 25.0):
        g = make_grid(h=h)
        m = fault_mask(g, dip=60.0, width=300.0)
        p, k = solve_steady(g, m, R=100.0)
        o = steady_obs(g, p, k, m)
        rows.append(dict(config=f"h{int(h)}", h_m=h, nx=g["nx"], nz=g["nz"],
                         F=o["F_surf"], q_peak_mmyr=o["q_peak_mmyr"],
                         q_avg_mmyr=o["q_avg_mmyr"], E=o["E_surf"]))
    return rows


def run_s3_all(g):
    cyc_rows, sum_rows = [], []
    for name, kw in S3_SCEN:
        R_open = kw.get("R_open", 1000.0)
        dt_open = 0.05 * (1000.0 / R_open)
        t0 = time.time()
        rows, steps, t_end = run_valve(g, cycles=S3_CYCLES, dt_seal=2.0, dt_open=dt_open,
                                       p_init="linear", **kw)
        q0 = kw.get("q0_mmyr", 0.5) / MMYR
        for r in rows:
            cfg = f"{name}_c{r['cycle']:02d}"
            per = r["period_yr"]
            frac = (r["event_vol_m3_per_m"] / (q0 * g["W"] * per * SEC_YR)) if per else None
            cyc_rows.append(dict(config=cfg, scenario=name, cycle=r["cycle"],
                                 period_yr=per, open_dur_yr=r["open_dur_yr"],
                                 p_peak_MPa=r["p_peak_MPa"], event_vol_m3_per_m=r["event_vol_m3_per_m"],
                                 peak_flux_mmyr=r["peak_flux_mmyr"], pulse_share=frac,
                                 t_open_yr=r["t_open_yr"]))
        late = [r for r in rows if r["cycle"] >= S3_SUMMARY_FROM]
        per = np.array([r["period_yr"] for r in late if r["period_yr"] is not None], float)
        od = np.array([r["open_dur_yr"] for r in late], float)
        vol = np.array([r["event_vol_m3_per_m"] for r in late], float)
        pk = np.array([r["peak_flux_mmyr"] for r in late], float)
        q0v = q0
        share = vol / (q0v * g["W"] * per * SEC_YR)
        sum_rows.append(dict(
            config=name, S_s=kw.get("S_s", 1.0e-10), R_open=R_open, q0_mmyr=kw.get("q0_mmyr", 0.5),
            n_cycles=len(late), period_mean_yr=per.mean(), period_sd_yr=per.std(ddof=1),
            open_dur_mean_yr=od.mean(), event_vol_mean_m3_per_m=vol.mean(),
            event_vol_sd_m3_per_m=vol.std(ddof=1), peak_flux_mean_mmyr=pk.mean(),
            pulse_share_mean=share.mean(), steps=steps, t_end_yr=t_end,
            wall_seconds=time.time() - t0,
        ))
        print(f"[s3] {name}: steps={steps} wall={time.time()-t0:.1f}s "
              f"period={per.mean():.1f}+-{per.std(ddof=1):.1f} vol={vol.mean():.0f}", flush=True)
    return cyc_rows, sum_rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="s1,s2,grid,flow,s3", help="comma list of s1,s2,grid,flow,s3")
    args = ap.parse_args(argv)
    only = set(args.only.split(","))

    g = make_grid()
    t_start = time.time()
    meta_path = RES / "run_meta.json"
    meta = {}
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            meta = {}
    meta.update(dict(W_m=g["W"], D_m=g["D"], h_m=g["h"], nx=g["nx"], nz=g["nz"],
                     mu_Pa_s=MU, k_bg_m2=K_BG, seconds_per_year=SEC_YR,
                     python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
                     numpy_version=np.__version__, scipy_version=scipy.__version__))

    if "s1" in only:
        rows = run_s1(g)
        _write_csv(RES / "table_s1.csv", rows,
                   ["config", "R", "dip_deg", "width_m", "F_surf", "E_surf", "q_peak_mmyr",
                    "q_avg_mmyr", "W50_km", "F_mid", "E_mid", "F_base", "mass_balance_err"])
        meta["n_s1"] = len(rows)
        meta["s1_solves"] = len(rows)
        print("[s1]", len(rows), "rows", flush=True)

    if "s2" in only:
        rows = run_s2(g)
        _write_csv(RES / "table_s2.csv", rows,
                   ["config", "width_m", "tip_m", "jog_a_m", "jog_b_m", "R", "F_surf", "E_surf",
                    "F_mid", "E_mid", "F_base", "q_peak_mmyr", "q_avg_mmyr", "W50_km",
                    "mass_balance_err"])
        meta["n_s2"] = len(rows)
        print("[s2]", len(rows), "rows", flush=True)

    if "grid" in only:
        rows = run_gridcheck()
        _write_csv(RES / "table_grid.csv", rows,
                   ["config", "h_m", "nx", "nz", "F", "q_peak_mmyr", "q_avg_mmyr", "E"])
        print("[grid]", len(rows), "rows", flush=True)

    if "flow" in only:
        rows = run_flow(g)
        _write_csv(RES / "table_flow.csv", rows, ["config", "R", "p_flow_mpa"])
        meta["n_flow"] = len(rows)
        print("[flow]", len(rows), "rows", flush=True)

    if "s3" in only:
        cyc, summ = run_s3_all(g)
        _write_csv(RES / "raw_s3.csv", cyc,
                   ["config", "scenario", "cycle", "period_yr", "open_dur_yr", "p_peak_MPa",
                    "event_vol_m3_per_m", "peak_flux_mmyr", "pulse_share", "t_open_yr"])
        _write_csv(RES / "table_s3.csv", summ,
                   ["config", "S_s", "R_open", "q0_mmyr", "n_cycles", "period_mean_yr",
                    "period_sd_yr", "open_dur_mean_yr", "event_vol_mean_m3_per_m",
                    "event_vol_sd_m3_per_m", "peak_flux_mean_mmyr", "pulse_share_mean",
                    "steps", "t_end_yr", "wall_seconds"])
        meta["n_s3_cycles"] = len(cyc)
        meta["n_s3_scenarios"] = len(summ)
        meta["s3_cycles_per_scenario"] = S3_CYCLES
        meta["s3_summary_from"] = S3_SUMMARY_FROM
        print("[s3] done", flush=True)

    params = dict(
        W_km=W_DEF / 1000.0, D_km=D_DEF / 1000.0, h_m=H_DEF, nx=g["nx"], nz=g["nz"],
        mu_pa_s=MU, k_bg_m2=K_BG, dP_mpa=20.0, fault_width_m=300.0, dip_deg=60.0,
        q0_mmyr=0.5, S_s=1.0e-10, R_seal=0.01, R_open=1000.0,
        p_fail_mpa=15.0, p_close_mpa=5.0, monitor_depth_m=1000.0,
        dt_seal_yr=2.0, dt_open_yr=0.05, s3_cycles=S3_CYCLES, s3_summary_from=S3_SUMMARY_FROM,
        q0_low_mmyr=0.25, q0_high_mmyr=1.0, Ss_low=3.0e-11, Ss_high=3.0e-10,
        Ropen_low=100.0, Ropen_high=10000.0,
        w_thin_m=100.0, w_wide_m=1000.0, tip_shallow_m=2000.0, tip_deep_m=4000.0,
        lens_a_m=1500.0, lens_b_m=750.0, R_s1_min=10.0, R_s1_max=10000.0,
        dip_min=30.0, dip_max=90.0,
    )
    (RES / "params.json").write_text(json.dumps(params, indent=2), encoding="utf-8")

    (RES / "run_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("walls", round(time.time() - t_start, 1), "s")


if __name__ == "__main__":
    main()
