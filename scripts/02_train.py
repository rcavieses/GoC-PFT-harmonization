"""Train one random forest per PFT on the overlap year and cross-validate it.

Inputs : OLCI PFTs (paths.olci_file) and merged-sensor PFTs for the
         overlap year (paths.target), both monthly on the 4 km grid.
Outputs: models/rf_<PFT>.joblib, results/cv_folds.csv, results/cv_summary.csv
"""

import argparse
import warnings

import pandas as pd

from goc_pft import model as rf
from goc_pft import validation as val
from goc_pft.config import load_config
from goc_pft.features import build_table
from goc_pft.io import open_pft, select_period
from goc_pft.masks import build_mask


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pfts", nargs="*", help="Subset of PFT variables (default: all in config)")
    args = ap.parse_args()
    cfg = load_config(args.config)
    paths, per = cfg["paths"], cfg["periods"]
    pfts = args.pfts or cfg["pft"]["variables"]

    olci = select_period(open_pft(paths["olci_file"], pfts, cfg["region"]), per["overlap_start"], per["overlap_end"])
    target = select_period(open_pft(paths["target"], pfts, cfg["region"]), per["overlap_start"], per["overlap_end"])
    if not (olci.lat.equals(target.lat) and olci.lon.equals(target.lon)):
        warnings.warn("Target grid differs from the OLCI grid; regridding target by nearest neighbour.")
        target = target.interp(lat=olci.lat, lon=olci.lon, method="nearest")
    mask = build_mask(olci, cfg["region"])

    folds = []
    for pft in pfts:
        df = build_table(olci[pft], target[pft], cfg, mask)
        print(f"{pft}: {len(df):,} matched pixel-months")
        for scheme in cfg["validation"]["schemes"]:
            cv = val.cross_validate(df, cfg["model"], cfg["validation"], scheme)
            cv.insert(0, "pft", pft)
            folds.append(cv)
        rf.save(rf.fit(df, cfg["model"]), paths["models"], pft)

    folds = pd.concat(folds, ignore_index=True)
    paths["results"].mkdir(parents=True, exist_ok=True)
    folds.to_csv(paths["results"] / "cv_folds.csv", index=False)
    summary = val.summarize(folds)
    summary.to_csv(paths["results"] / "cv_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
