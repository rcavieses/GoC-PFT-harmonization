"""Main results figure for the Track A article: single-sensor DNN vs GlobColour, one domain.

(a, b) Regional mean log10 PFT, GlobColour vs the single-sensor DNN (+-1 sd of the median
pixel), with the May 2016 (GlobColour PFTs switch to OLCI) and May 2018 transitions and the
Pettitt change point of the difference GlobColour - DNN marked.
(c, d) Step of the difference GlobColour - DNN at each transition (mean of the 24 months
after minus the 24 months before, deseasonalized, log10) per PFT, with 95 % intervals from
the autocorrelation-adjusted standard error; filled = adjusted p < 0.05. Natural variability
common to both series cancels in the difference, so a step left in it is a change of
GlobColour relative to the single-sensor series.

Reads <domain>/compare_regional_series.csv and <domain>/compare_breaks_diff.csv written by
eof_03_predict_compare.py.

    python scripts/fig_main_results.py C:/datos/goc-pft/results/eof_modisa_2012-05_2015-04 --domain golfo_total
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

INK, INK2, GRID = "#222222", "#6b6b6b", "#e6e6e6"
GC, DNN, PET = "#3a3a3a", "#257de0", "#f47230"  # GlobColour ink, DNN slot 1, Pettitt slot 2
BREAKS = {"2016-05-01": "May 2016, switch to OLCI-only PFTs", "2018-05-01": "May 2018"}
SERIES_PFTS = ["DIATO", "PROKAR"]
STEP_PFTS = ["DIATO", "MICRO", "DINO", "GREEN", "HAPTO", "PICO", "PROKAR", "PROCHLO"]  # NANO == HAPTO
NAMES = {"DIATO": "Diatoms", "MICRO": "Microplankton", "DINO": "Dinoflagellates", "GREEN": "Green algae",
         "HAPTO": "Haptophytes/nano", "PICO": "Picoplankton", "PROKAR": "Prokaryotes*",
         "PROCHLO": "Prochlorococcus*"}
DOMAIN_LABEL = {"golfo_total": "Gulf of California", "caja_completa": "whole box",
                "golfo_costa": "coastal Gulf", "golfo_oceano": "oceanic Gulf"}


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=8)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path, help="results/<model tag>")
    ap.add_argument("--domain", default="golfo_total")
    ap.add_argument("--model", default="dnn")
    ap.add_argument("--sensor-label", default="MODIS-Aqua")
    args = ap.parse_args()
    res = args.results / args.domain
    series = pd.read_csv(res / "compare_regional_series.csv", header=[0, 1], index_col=0, skiprows=[2])
    series.index = pd.to_datetime(series.index)
    diff = pd.read_csv(res / "compare_breaks_diff.csv", parse_dates=["date"])
    diff = diff[(diff["model"] == args.model) & diff["deseasonalized"]]
    pett = diff[diff["test"] == "pettitt"].set_index("pft")
    forced = diff[diff["test"] == "forced"]
    where = DOMAIN_LABEL.get(args.domain, args.domain)

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titlesize": 9, "axes.labelsize": 8})
    fig = plt.figure(figsize=(10, 7.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.05], hspace=0.42, wspace=0.42)

    for i, p in enumerate(SERIES_PFTS):
        ax = fig.add_subplot(gs[0, i])
        s = series[p]
        t = s.index
        m = s[args.model]
        if "dnn_median_sd" in s and args.model == "dnn":
            ax.fill_between(t, m - s["dnn_median_sd"], m + s["dnn_median_sd"], color=DNN, alpha=0.18, lw=0)
        ax.plot(t, s["globcolour"], color=GC, lw=1.6)
        ax.plot(t, m, color=DNN, lw=1.6)
        for d in BREAKS:
            ax.axvline(pd.Timestamp(d), color=INK2, lw=0.8, ls=(0, (3, 3)))
            ax.text(pd.Timestamp(d) - pd.Timedelta(days=25), 0.98, pd.Timestamp(d).strftime("%b %Y"),
                    fontsize=7, color=INK2, ha="right", va="top", transform=ax.get_xaxis_transform())
        if p in pett.index and pd.notna(pett.loc[p, "date"]):
            pd_ = pd.Timestamp(pett.loc[p, "date"])
            ax.axvline(pd_, color=PET, lw=1.2)
            ax.text(pd_ + pd.Timedelta(days=25), 0.90, f"Pettitt {pd_:%b %Y}", fontsize=7, color=INK,
                    ha="left", va="top", transform=ax.get_xaxis_transform(),
                    bbox={"fc": "white", "ec": "none", "pad": 1.0, "alpha": 0.85})
        ax.set_xlim(t[0], t[-1])
        ax.set_title(f"({'ab'[i]}) {NAMES[p].rstrip('*')}: {where} mean", loc="left", color=INK)
        ax.set_ylabel(f"log10 {p} (mg m$^{{-3}}$)")
        style(ax)

    for j, d in enumerate(BREAKS):
        ax = fig.add_subplot(gs[1, j])
        b = forced[forced["date"] == pd.Timestamp(d)].set_index("pft")
        y = np.arange(len(STEP_PFTS))[::-1]
        lim = 0.18
        for k, p in enumerate(STEP_PFTS):
            if p not in b.index:
                continue
            r = b.loc[p]
            half = 1.96 * r["se_adj"]
            ax.plot([r["step"] - half, r["step"] + half], [y[k], y[k]], color=DNN, lw=1.4, zorder=2)
            filled = r["p_adj"] < 0.05
            ax.scatter(r["step"], y[k], s=46, zorder=3, color=DNN if filled else "white", edgecolor=DNN, linewidth=1.6)
            lim = max(lim, abs(r["step"]) + half + 0.02)
        ax.axvline(0, color=INK2, lw=0.8)
        ax.set_yticks(y, [NAMES[p] for p in STEP_PFTS], fontsize=8, color=INK)
        ax.set_xlabel(f"step of GlobColour − {args.model.upper()} (log10; 24 months after − before)")
        ax.set_title(f"({'cd'[j]}) {BREAKS[d]}", loc="left", color=INK)
        style(ax)
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(-lim, lim)

    h = [Line2D([], [], color=GC, lw=1.6, label="GlobColour (merged ≤ Apr 2016, OLCI after)"),
         Line2D([], [], color=DNN, lw=1.6, label=f"{args.model.upper()}, single sensor ({args.sensor_label}) ±1 sd"),
         Line2D([], [], color=PET, lw=1.2, label="Pettitt change point of GlobColour − model"),
         Line2D([], [], ls="", marker="o", mfc=DNN, mec=DNN, label="step, adjusted p < 0.05 (±95 %)"),
         Line2D([], [], ls="", marker="o", mfc="white", mec=DNN, label="step n.s.")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.005))
    fig.text(0.15, 0.965, "* provisional: depends on SST (the glm without SST disagrees in 2016)",
             fontsize=7, color=INK2, ha="left", va="bottom")
    fig.subplots_adjust(bottom=0.13, top=0.93, left=0.15, right=0.97)
    out = args.results / f"fig_main_results_{args.domain}.png"
    fig.savefig(out, dpi=300)
    fig.savefig(out.with_suffix(".pdf"))
    print(f"Wrote {out} and .pdf")


if __name__ == "__main__":
    main()
