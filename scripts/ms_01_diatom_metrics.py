"""The manuscript's diatom metrics on the single-sensor reconstruction (and on GlobColour L3 / L4).

Series (manuscript convention): unweighted spatial mean in mg m-3 over the valid pixels of the
manuscript polygon (13,928 px), and of the polygon minus the strip <= 10 km from the coast. Metrics,
for --end 2024-12 (as in the manuscript) and 2025-12:
  * Pettitt change point (deseasonalized log10) and step model (date, factor, block-permutation p);
  * % change of the mean, 2005-2009 -> 2015-2019;
  * seasonal amplitude (robust STL, period 12) before 2012 and from 2012, and its % change;
  * biomass-weighted composition of DIATO, DINO, GREEN, HAPTO, PROKAR in 2002-07..2011 and 2017..end.
MODIS-Aqua drifts from 2022: with --pred-check (VIIRS-SNPP predictions) the MODIS - VIIRS difference
of the model series is tested for a step in 2022-01 and the composition is recomputed with VIIRS in
2022..end (splice).

Usage:
  python scripts/ms_01_diatom_metrics.py --pred <predict_modisa_2002-07_2025-12.nc> \
      [--pred-check <predict_viirsn_...nc>] [--models dnn glm_sst] [--out <dir>]
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from goc_pft import manuscript_metrics as mm
from goc_pft.config import load_config
from goc_pft.homogeneity import forced_break
from goc_pft.io import open_pft
from goc_pft.masks import coast_distance_km, domain_masks, land_from_product

PER_A, PER_B = ("2002-07", "2011-12"), ("2017-01", None)


def lin_mean(da: xr.DataArray) -> pd.Series:
    s = da.mean(("lat", "lon")).to_series()
    s.index = pd.to_datetime(s.index).to_period("M").to_timestamp()
    return s


def metrics(D: pd.DataFrame, end: str, n_perm: int) -> dict:
    d = D.loc["2002-07":end]
    s = d["DIATO"]
    cp = mm.change_points(np.log10(s), n_perm=n_perm)
    amp = mm.seasonal_amplitude(s)
    comp = mm.composition(d, {"A": PER_A, "B": (PER_B[0], end)})
    return {"pettitt": cp["pettitt_date"], "pettitt_p": cp["pettitt_p"], "step_date": cp["step_date"],
            "step_factor": cp["step_factor"], "step_p_perm": cp["step_p_perm"],
            "pct_2005_09_to_2015_19": mm.pct_change(s), "amp_before_2012": amp["amp_before"],
            "amp_from_2012": amp["amp_after"], "amp_change_pct": amp["amp_change_pct"],
            **{f"compA_{g}": comp.loc["A", g] for g in mm.G5},
            **{f"compB_{g}": comp.loc["B", g] for g in mm.G5},
            "n_months": int(s.notnull().sum())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--pred-check", default=None)
    ap.add_argument("--l3", default=None)
    ap.add_argument("--models", nargs="+", default=["dnn", "glm_sst"])
    ap.add_argument("--ms-masks", default=None,
                    help="Manuscript masks cut to the box (l3_01b ..._masks.nc): adds the depth >= 50 m and "
                         ">= 10 km mask of the manuscript (m_d_prof_ge50m_y_dist_ge10km)")
    ap.add_argument("--flags", default=None,
                    help="extrapolation_by_month.csv: adds the % change computed only on unflagged months")
    ap.add_argument("--n-perm", type=int, default=500)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cfg = load_config(a.config)
    pfts = cfg["pft"]["variables"]
    out = Path(a.out) if a.out else cfg["paths"]["results"] / "ms_metrics"
    out.mkdir(parents=True, exist_ok=True)

    L4 = open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"])
    doms = domain_masks(L4, cfg["domains"], pfts)
    poly = doms["poligono_manuscrito"]
    dist = coast_distance_km(land_from_product(L4, pfts))
    masks = {"poligono": poly, "poligono_dist_ge10km": poly & (dist >= 10)}
    if a.ms_masks:
        K = xr.open_dataset(a.ms_masks).reindex(lat=L4.lat, lon=L4.lon, method="nearest", tolerance=1e-3)
        masks["poligono_prof50_dist10"] = K["m_d_prof_ge50m_y_dist_ge10km"].fillna(0).astype(bool)
    ok_months = None
    if a.flags:
        fl = pd.read_csv(a.flags, index_col=0, parse_dates=True)
        ok_months = fl.index[~fl["flag"].astype(bool)]
    pd.Series({k: int(v.sum()) for k, v in masks.items()}).to_csv(out / "mask_pixels.csv")

    pred = xr.open_dataset(a.pred)
    l3_file = a.l3 or Path(cfg["paths"]["raw"]) / "globcolour_l3_pft_4km_monthly.nc"
    L3 = xr.open_dataset(l3_file).reindex(lat=L4.lat, lon=L4.lon, method="nearest", tolerance=1e-3)
    series = {}
    for mname, m in masks.items():
        for p in pfts:
            for k in a.models:
                series[(mname, k, p)] = lin_mean(pred[f"{p}_{k}"].where(m))
            series[(mname, "GC_L3", p)] = lin_mean(L3[p].where(m))
            series[(mname, "GC_L4", p)] = lin_mean(L4[p].where(m))
    S = pd.DataFrame(series)
    S.to_csv(out / "series_linear_means.csv")

    rows = []
    for (mname, src) in sorted({(c[0], c[1]) for c in S.columns}):
        D = S[mname][src].dropna(how="all")
        for end in ("2024-12", "2025-12"):
            if D.index.max() < pd.Timestamp(end):
                continue
            r = {"mask": mname, "series": src, "end": end, **metrics(D, end, a.n_perm)}
            if ok_months is not None and src in a.models:
                # Unflagged months only, seasonally balanced (they cluster in summer-autumn before 2008)
                pc, nm = mm.pct_change_balanced(D["DIATO"], keep=ok_months)
                r["pct_2005_09_to_2015_19_unflagged_balanced"] = pc
                r["n_calendar_months_unflagged"] = nm
                r["n_unflagged_2005_09"] = int(D["DIATO"].reindex(ok_months)["2005":"2009"].notnull().sum())
                r["pct_2005_09_to_2015_19_balanced_all"] = mm.pct_change_balanced(D["DIATO"])[0]
                r["pct_2008_11_to_2015_19"] = mm.pct_change(D["DIATO"], a=("2008", "2011"))
            rows.append(r)
            print(mname, src, end, flush=True)

    if a.pred_check:
        chk = xr.open_dataset(a.pred_check)
        for mname, m in masks.items():
            for k in a.models:
                common = pred[f"DIATO_{k}"].sel(time=chk.time).notnull() & chk[f"DIATO_{k}"].notnull() & m
                v = {p: lin_mean(chk[f"{p}_{k}"].where(common)) for p in pfts}
                mo = {p: lin_mean(pred[f"{p}_{k}"].sel(time=chk.time).where(common)) for p in pfts}
                diff = np.log10(mo["DIATO"]) - np.log10(v["DIATO"])
                fb = forced_break(diff - diff.groupby(diff.index.month).transform("mean"), "2022-01", 24)
                rows.append({"mask": mname, "series": f"check_MODIS_minus_VIIRS_{k}", "end": "2025-12",
                             "step_date": "2022-01", "step_factor": 10 ** fb["step"], "step_p_perm": fb["p_adj"],
                             "pct_2005_09_to_2015_19": np.nan,
                             "mean_diff_2018_21": float(diff["2018":"2021"].mean()),
                             "mean_diff_2022_25": float(diff["2022":"2025"].mean())})
                # Splice: MODIS model series up to 2021, VIIRS from 2022 (same model kind)
                D = S[mname][k].copy()
                for p in pfts:
                    vv = lin_mean(chk[f"{p}_{k}"].where(m))
                    D.loc["2022-01":, p] = vv.reindex(D.loc["2022-01":].index).values
                for end in ("2024-12", "2025-12"):
                    rows.append({"mask": mname, "series": f"{k}_MODIS_to2021_VIIRS_from2022", "end": end,
                                 **metrics(D, end, a.n_perm)})
    R = pd.DataFrame(rows)
    R.to_csv(out / "diatom_metrics.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 40):
        print(R.round(3).to_string(index=False))
    print(f"Results in {out}")


if __name__ == "__main__":
    main()
