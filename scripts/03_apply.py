"""Build the harmonized PFT series.

Merged-sensor PFTs before the transition month + OLCI PFTs corrected with
the trained models from the transition month onward. The study mask is
applied to the whole record, because the models are only valid inside the
domain they were trained on.

Output: paths.harmonized_file
"""

import argparse
import warnings

import pandas as pd
import xarray as xr

from goc_pft import model as rf
from goc_pft.config import load_config
from goc_pft.io import open_pft, write_netcdf
from goc_pft.masks import build_mask


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pfts", nargs="*")
    args = ap.parse_args()
    cfg = load_config(args.config)
    paths = cfg["paths"]
    pfts = args.pfts or cfg["pft"]["variables"]
    t0 = pd.Timestamp(cfg["periods"]["transition"])

    merged = open_pft(paths["merged_file"], pfts, cfg["region"])
    olci = open_pft(paths["olci_file"], pfts, cfg["region"])
    if not (merged.lat.equals(olci.lat) and merged.lon.equals(olci.lon)):
        warnings.warn("Merged and OLCI grids differ; regridding merged by nearest neighbour.")
        merged = merged.interp(lat=olci.lat, lon=olci.lon, method="nearest")
    mask = build_mask(olci, cfg["region"])

    pre = merged.sel(time=merged.time < t0).where(mask)
    post = olci.sel(time=olci.time >= t0)

    out = xr.Dataset()
    for pft in pfts:
        corrected = rf.correct_field(rf.load(paths["models"], pft), post[pft], cfg, mask)
        out[pft] = xr.concat([pre[pft], corrected], dim="time")
        print(f"{pft}: harmonized {out[pft].time.size} months")

    out.attrs.update({
        "title": "Gulf of California GlobColour PFTs harmonized across the 2016 merged-to-OLCI transition",
        "method": "Random forest per PFT (Xi et al. 2025 approach), trained on the overlap year",
        "transition": str(t0.date()),
    })
    write_netcdf(out, paths["harmonized_file"])
    print(f"Wrote {paths['harmonized_file']}")


if __name__ == "__main__":
    main()
