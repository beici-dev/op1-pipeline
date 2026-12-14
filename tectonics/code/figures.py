# SPDX-License-Identifier: Apache-2.0
"""Draw the five manuscript figures from the saved result tables."""
from __future__ import annotations

import pathlib
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon, Rectangle

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figstyle  # noqa: E402
from figstyle import GOLD, GREY, INK, MUTED, RUST, TEAL, label_panel, save  # noqa: E402
import cmcrameri.cm as cmc  # noqa: E402


def _domain(ax, title):
    ax.set_xlim(0, 14)
    ax.set_ylim(8, 0)
    ax.set_aspect("equal")
    ax.add_patch(Rectangle((0, 0), 14, 8, fill=False, lw=1.0, ec=INK, zorder=3))
    ax.set_xticks([0, 7, 14])
    ax.set_yticks([0, 4, 8])
    ax.set_xlabel("x (km)")
    ax.set_ylabel("depth z (km)")
    ax.grid(False)
    ax.set_title(title, fontsize=7.4, pad=4)


def _band(ax, top_z, width_km=0.3, R=100):
    """A planar fault dipping 60 deg, width perpendicular to the plane."""
    dip = np.radians(60.0)
    dx = 1.0 / np.tan(dip)
    # centre line from bottom (z=8) to top_z
    xb = 7.0 + (8.0 - top_z) * dx / 2.0
    xt = 7.0 - (8.0 - top_z) * dx / 2.0
    nx, nz = np.cos(dip) * width_km / 2.0, np.sin(dip) * width_km / 2.0
    # perpendicular to the fault line
    px, pz = np.sin(dip) * width_km / 2.0, -np.cos(dip) * width_km / 2.0
    pts = [(xb + px, 8 + pz), (xt + px, top_z + pz), (xt - px, top_z - pz), (xb - px, 8 - pz)]
    ax.add_patch(Polygon(pts, closed=True, fc=TEAL, ec="none", alpha=0.75, zorder=4))
    return xt, top_z


def fig1_model():
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.75), sharey=True)
    for ax, title in zip(axes, ["(a) through fault", "(b) blind fault", "(c) fault + dilational lens"]):
        _domain(ax, title)
        ax.add_patch(Rectangle((0, 0), 14, 8, fc="#f3f7f8", ec="none", zorder=0))
        # boundary conditions on the frame
        for x in (2.0, 7.0, 12.0):
            ax.annotate("", xy=(x, -0.05), xytext=(x, -0.75),
                        arrowprops=dict(arrowstyle="-|>", color=RUST, lw=0.7), clip_on=False)
        for x in (3.2, 7.0, 10.8):
            ax.annotate("", xy=(x, 8.05), xytext=(x, 8.55),
                        arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=0.7), clip_on=False)
        ax.text(0.35, 0.38, "$p'=0$", fontsize=5.6, color=RUST, va="top")
        ax.text(0.35, 7.62, "$\\Delta P=20$ MPa", fontsize=5.6, color=TEAL, va="bottom")
        ax.text(13.65, 4.0, "no flow", fontsize=5.2, color=MUTED, ha="right", va="center", rotation=90)
    for ax in axes[1:]:
        ax.tick_params(labelleft=False)
        ax.set_ylabel("")
    axes[0].set_ylabel("depth $z$ (km)")

    # (a)
    _band(axes[0], 0.0)
    axes[0].annotate("$k_f=R\\,k_{bg}$", xy=(5.35, 2.8), xytext=(1.0, 2.6),
                     fontsize=5.8, color=INK,
                     arrowprops=dict(arrowstyle="->", lw=0.5, color=MUTED))
    # (b) blind tip at 2 km
    xt, zt = _band(axes[1], 2.0)
    axes[1].plot([xt], [zt], "o", ms=3.2, color=RUST, zorder=5)
    axes[1].annotate("tip, 2 km", xy=(xt, zt), xytext=(xt - 3.3, zt + 0.8), fontsize=5.6,
                     color=RUST, arrowprops=dict(arrowstyle="->", lw=0.5, color=RUST))
    # (c) lens
    _band(axes[2], 0.0)
    axes[2].add_patch(Ellipse((7.0, 4.0), 3.0, 1.5, fc=GOLD, ec="none", alpha=0.85, zorder=5))
    axes[2].annotate("lens $2a\\times2b$", xy=(7.5, 4.2), xytext=(0.8, 5.8), fontsize=5.6,
                     color=INK, arrowprops=dict(arrowstyle="->", lw=0.5, color=MUTED))
    fig.subplots_adjust(wspace=0.10, top=0.88, bottom=0.23)
    fig.savefig(FIG / "fig1_model.png", bbox_inches="tight")
    plt.close(fig)
    print("fig1_model.png")


def fig2_s1():
    d = pd.read_csv(RES / "table_s1.csv")
    stats = pd.read_csv(RES / "stats.csv").set_index("config")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.9))
    dips = sorted(d.dip_deg.unique())
    colors = [cmc.batlow(v) for v in np.linspace(0.12, 0.88, len(dips))]
    for dip, color in zip(dips, colors):
        sub = d[d.dip_deg == dip].sort_values("R")
        lw = 1.7 if dip == 60 else 1.0
        ms = 4.2 if dip == 60 else 3.0
        ax1.plot(sub.R, sub.F_surf, "o-", color=color, lw=lw, ms=ms,
                 mfc="white" if dip != 60 else color, mew=1.0,
                 label=f"{dip:.0f}°", zorder=3 if dip == 60 else 2)
    ax1.set_xscale("log")
    ax1.set_xlabel("permeability contrast $R$")
    ax1.set_ylabel("surface discharge share $F$")
    ax1.set_ylim(0, 1.05)
    ax1.legend(title="dip", ncol=2, loc="upper left", title_fontsize=6.4, handlelength=1.2)
    label_panel(ax1, "a")

    sub = d[d.dip_deg == 60].sort_values("R")
    x = np.log10(sub.R.to_numpy(float))
    y = np.log(sub.F_surf.to_numpy(float) / (1 - sub.F_surf.to_numpy(float)))
    b, a = np.polyfit(x, y, 1)
    xx = np.linspace(x.min(), x.max(), 50)
    ax2.plot(10 ** sub.R, sub.F_surf, "o", color=RUST, ms=4.2, zorder=3)
    ax2.plot(10 ** xx, 1 / (1 + np.exp(-(a + b * xx))), color=RUST, lw=1.3, zorder=2)
    r2 = float(stats.loc["s1_logit_slope_dip60", "r2"])
    ax2.text(0.04, 0.93,
             f"dip 60°\nslope = {b:.2f} per decade\n$R^2$ = {r2:.4f}",
             transform=ax2.transAxes, va="top", fontsize=6.0, color=INK)
    ax2.set_xscale("log")
    ax2.set_xlabel("permeability contrast $R$")
    ax2.set_ylabel("surface discharge share $F$")
    ax2.set_ylim(0, 1.05)
    ax2.set_xlim(7, 15000)
    label_panel(ax2, "b")
    save(fig, FIG / "fig2_s1.png")
    print("fig2_s1.png")


def fig3_s2():
    d = pd.read_csv(RES / "table_s2.csv")
    names = {
        "homogeneous": "homogeneous",
        "through_w100": "through, w=100 m",
        "through_w300": "through, w=300 m",
        "through_w1000": "through, w=1000 m",
        "blind_tip2000": "blind, tip 2 km",
        "blind_tip4000": "blind, tip 4 km",
        "dilational_lens": "+ dilational lens",
    }
    d["label"] = d.config.map(names)
    y = np.arange(len(d))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for i, row in d.iterrows():
        if np.isfinite(row.F_surf):
            ax1.plot([row.F_mid, row.F_surf], [i, i], color=GREY, lw=1.6, zorder=1)
            ax1.scatter(row.F_surf, i, s=28, color=TEAL, zorder=3, edgecolors="white", linewidths=0.5)
        ax1.scatter(row.F_mid, i, s=24, facecolors="white", edgecolors=RUST, linewidths=1.0, zorder=4)
    ax1.set_yticks(y)
    ax1.set_yticklabels(d.label, fontsize=6.4)
    ax1.set_ylim(-0.6, len(d) - 0.4)
    ax1.set_xlim(0, 1.0)
    ax1.set_xlabel("flow share")
    ax1.scatter([], [], s=28, color=TEAL, label="surface share $F$")
    ax1.scatter([], [], s=24, facecolors="white", edgecolors=RUST, linewidths=1.0, label="mid-depth $F_{mid}$")
    ax1.legend(loc="lower right", handletextpad=0.4)
    ax1.grid(axis="y", visible=False)
    label_panel(ax1, "a")

    ax2.hlines(y, 0.2, d.q_peak_mmyr, color=GREY, lw=1.2, zorder=1)
    ax2.scatter(d.q_peak_mmyr, y, s=30, color=RUST, zorder=3, edgecolors="white", linewidths=0.5)
    for i, v in enumerate(d.q_peak_mmyr):
        ax2.text(v * 1.15, i, f"{v:.2f}", va="center", fontsize=5.6, color=INK)
    ax2.set_xscale("log")
    ax2.set_xlim(0.2, 120)
    ax2.set_xlabel("surface peak flux $q_{peak}$ (mm/yr)")
    ax2.grid(axis="y", visible=False)
    label_panel(ax2, "b")
    save(fig, FIG / "fig3_s2.png")
    print("fig3_s2.png")


def fig4_s3():
    raw = pd.read_csv(RES / "raw_s3.csv")
    s3 = pd.read_csv(RES / "table_s3.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.9))
    order = ["base", "Ss_low", "Ss_high", "Ropen_high", "q0_low", "q0_high"]
    colors = [RUST if s == "base" else cmc.batlow(v) for s, v in zip(order, np.linspace(0.25, 0.9, len(order)))]
    for s, color in zip(order, colors):
        sub = raw[raw.scenario == s].sort_values("cycle")
        sub = sub[sub.period_yr.notna()]
        ax1.plot(sub.cycle, sub.period_yr, "o-", ms=2.6, lw=1.5 if s == "base" else 0.9,
                 color=color, label=s, alpha=0.95)
    ax1.set_yscale("log")
    ax1.set_xlabel("cycle number")
    ax1.set_ylabel("cycle period (yr)")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=3, handlelength=1.2,
               fontsize=5.4, columnspacing=0.8, labelspacing=0.25)
    label_panel(ax1, "a")

    for i, row in s3.iterrows():
        color = RUST if row.config == "base" else TEAL
        ax2.scatter(row.period_mean_yr, row.peak_flux_mean_mmyr, s=34, color=color,
                    edgecolors="white", linewidths=0.6, zorder=3)
        ax2.annotate(row.config, (row.period_mean_yr, row.peak_flux_mean_mmyr),
                     textcoords="offset points", xytext=(4, 4), fontsize=5.6, color=INK)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlabel("mean period (yr)")
    ax2.set_ylabel("mean peak flux (mm/yr)")
    ax2.set_xlim(200, 20000)
    ax2.set_ylim(200, 6000)
    label_panel(ax2, "b")
    save(fig, FIG / "fig4_s3.png")
    print("fig4_s3.png")


def fig5_grid():
    g = pd.read_csv(RES / "table_grid.csv").sort_values("h_m", ascending=False)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.8, 2.5))
    ax1.plot(g.h_m, g.F, "o-", color=TEAL, lw=1.3, ms=4.2, mfc="white", mew=1.2)
    for h, v in zip(g.h_m, g.F):
        ax1.annotate(f"{v:.3f}", (h, v), textcoords="offset points", xytext=(0, 6),
                     ha="center", fontsize=5.8, color=INK)
    ax1.set_xlabel("grid spacing $h$ (m)")
    ax1.set_ylabel("surface discharge share $F$")
    ax1.set_xticks(g.h_m)
    ax1.set_xlim(112, 13)
    ax1.set_ylim(g.F.min() - 0.02, g.F.max() + 0.03)
    label_panel(ax1, "a")

    ax2.plot(g.h_m, g.q_peak_mmyr, "s-", color=RUST, lw=1.3, ms=4.2, mfc="white", mew=1.2)
    for h, v in zip(g.h_m, g.q_peak_mmyr):
        ax2.annotate(f"{v:.1f}", (h, v), textcoords="offset points", xytext=(0, 6),
                     ha="center", fontsize=5.8, color=INK)
    ax2.set_xlabel("grid spacing $h$ (m)")
    ax2.set_ylabel("peak flux $q_{peak}$ (mm/yr)")
    ax2.set_xticks(g.h_m)
    ax2.set_xlim(112, 13)
    ax2.set_ylim(g.q_peak_mmyr.min() - 4, g.q_peak_mmyr.max() + 7)
    label_panel(ax2, "b")
    save(fig, FIG / "fig5_grid.png")
    print("fig5_grid.png")


if __name__ == "__main__":
    fig1_model(); fig2_s1(); fig3_s2(); fig4_s3(); fig5_grid()
