"""Homogeneity tests on regional series, before and after harmonization.

Pettitt change-point test plus forced-break tests at the known transition
dates (periods.known_breaks).

Outputs: results/regional_series.csv, results/homogeneity_pettitt.csv,
         results/homogeneity_forced.csv, results/fig_regional_series.png
"""

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from goc_pft.config import load_config
from goc_pft.homogeneity import deseasonalize, forced_break, pettitt, regional_series
from goc_pft.io import open_pft
from goc_pft.masks import build_mask


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pfts", nargs="*")
    args = ap.parse_args()
    cfg = load_config(args.config)
    paths, hcfg = cfg["paths"], cfg["homogeneity"]
    pfts = args.pfts or cfg["pft"]["variables"]

    sources = {
        "original": open_pft(paths["merged_file"], pfts, cfg["region"]),
        "harmonized": open_pft(paths["harmonized_file"], pfts, cfg["region"]),
    }
    mask = build_mask(sources["original"], cfg["region"])

    series, pt_rows, fb_rows = {}, [], []
    for pft in pfts:
        for label, ds in sources.items():
            s = regional_series(ds[pft], mask)
            if hcfg.get("deseasonalize", True):
                s = deseasonalize(s)
            series[(pft, label)] = s
            pt_rows.append({"pft": pft, "series": label, **pettitt(s)})
            for d in cfg["periods"]["known_breaks"]:
                fb_rows.append({"pft": pft, "series": label, **forced_break(s, d, hcfg["window_months"])})

    out = paths["results"]
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(series).to_csv(out / "regional_series.csv")
    pd.DataFrame(pt_rows).to_csv(out / "homogeneity_pettitt.csv", index=False)
    pd.DataFrame(fb_rows).to_csv(out / "homogeneity_forced.csv", index=False)

    fig, axes = plt.subplots(len(pfts), 1, figsize=(10, 2.2 * len(pfts)), sharex=True, squeeze=False)
    for ax, pft in zip(axes[:, 0], pfts):
        for label, ds in sources.items():
            series[(pft, label)].plot(ax=ax, lw=0.9, label=label)
        for d in cfg["periods"]["known_breaks"]:
            ax.axvline(pd.Timestamp(d), color="0.4", ls="--", lw=0.8)
        ax.set_ylabel(f"{pft}\nlog10 anom.")
    axes[0, 0].legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig_regional_series.png", dpi=200)
    print(pd.DataFrame(pt_rows).to_string(index=False))


if __name__ == "__main__":
    main()
