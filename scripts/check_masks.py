"""Map of the comparison domains over the mean chlorophyll, to check the Gulf polygon.

Background: mean log10 total chlorophyll of the merged product (MICRO + NANO + PICO), 2012-05..2016-04.
Overlays: Gulf polygon, coastal band (<= domains.coast_km) and ocean part of the Gulf.
Also compares golfo_total with the connected-component Gulf flag (covariates.gulf_flag).

    python scripts/check_masks.py            ->  results/diag/mask_check.png, domain_pixels.csv
"""

import argparse
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from goc_pft.config import load_config
from goc_pft.covariates import gulf_flag
from goc_pft.io import open_pft, select_period
from goc_pft.masks import coast_distance_km, domain_masks, land_from_product


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    args = ap.parse_args()
    cfg = load_config(args.config)
    pfts = cfg["pft"]["variables"]
    merged = open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"])
    doms = domain_masks(merged, cfg["domains"], pfts)
    land = land_from_product(merged, pfts)
    dist = coast_distance_km(land)

    tchl = select_period(merged, "2012-05", "2016-04")
    tchl = np.log10((tchl["MICRO"] + tchl["NANO"] + tchl["PICO"]).mean("time"))

    out = cfg["paths"]["results"] / "diag"
    out.mkdir(parents=True, exist_ok=True)
    counts = {k: int(v.sum()) for k, v in doms.items()}
    flag = gulf_flag(~land, cfg["region"].get("gulf_mouth"), cfg["region"].get("gulf_seed"))
    gulf_cc = flag == 1
    g = doms["golfo_total"]
    counts["gulf_flag_connected_component"] = int(gulf_cc.sum())
    counts["golfo_total_and_not_flag"] = int((g & ~gulf_cc).sum())
    counts["flag_and_not_golfo_total"] = int((gulf_cc & ~g).sum())
    pd.Series(counts, name="pixels").to_csv(out / "domain_pixels.csv")
    print(pd.Series(counts).to_string())

    fig, axs = plt.subplots(1, 2, figsize=(12, 6.2), sharey=True)
    lon, lat = merged["lon"], merged["lat"]
    for ax in axs:
        im = ax.pcolormesh(lon, lat, tchl, cmap="viridis", shading="auto")
        ax.set_aspect(1 / np.cos(np.deg2rad(26)))
        ax.set_xlabel("lon")
    axs[0].set_ylabel("lat")
    poly = json.load(open(cfg["domains"]["gulf_polygon"], encoding="utf-8"))
    ring = np.array(poly["features"][0]["geometry"]["coordinates"][0])
    axs[0].plot(ring[:, 0], ring[:, 1], color="w", lw=1.2)
    axs[0].contour(lon, lat, g.astype(float), levels=[0.5], colors="r", linewidths=1.0)
    axs[0].set_title(f"golfo_total (red, {counts['golfo_total']:,} px)\n"
                     "polygon in white (west edge over land)", fontsize=9)
    axs[0].set_xlim(float(lon.min()), float(lon.max()))
    axs[0].set_ylim(float(lat.min()), float(lat.max()))
    km = cfg["domains"]["coast_km"]
    axs[1].contour(lon, lat, doms["golfo_costa"].astype(float), levels=[0.5], colors="orange", linewidths=0.9)
    axs[1].contour(lon, lat, doms["golfo_oceano"].astype(float), levels=[0.5], colors="w", linewidths=0.9)
    for k, c in ((10, "pink"), (50, "cyan")):
        if f"golfo_costa_{k}km" in doms:
            axs[1].contour(lon, lat, dist.where(g).fillna(0) <= k, levels=[0.5], colors=c, linewidths=0.6)
    axs[1].set_title(f"golfo_costa <= {km} km (orange, {counts['golfo_costa']:,} px), golfo_oceano (white, "
                     f"{counts['golfo_oceano']:,} px)\nsensitivity: 10 km (pink), 50 km (cyan)", fontsize=9)
    fig.colorbar(im, ax=axs, shrink=0.7, label="mean log10 TChl-a (MICRO+NANO+PICO), 2012-05..2016-04")
    fig.savefig(out / "mask_check.png", dpi=150, bbox_inches="tight")
    print(f"Wrote {out / 'mask_check.png'}")


if __name__ == "__main__":
    main()
