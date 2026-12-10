"""GlobColour L3 (manuscript product) versus L4 (Track A teacher), and both versus the single-sensor models.

1. L3 - L4 by PFT and domain: difference series (regional log10 means over the pixel-months valid in
   both), Track A break tests (forced 24-month steps, Pettitt, n_eff-adjusted p) at 2012-05, 2016-05 and
   2018-05, stability before 2016-05 (Pettitt and Newey-West trend of the deseasonalized difference),
   and L3 coverage per month (% of valid pixel-days and % of pixels with >= 1 valid day).
2. GlobColour - model, with three references, for each prediction file (sensor) and model:
     L4      : L4 on every pixel-month where L4 and the model are valid (Track A);
     L3      : L3 on the pixel-months where L3, L4 and the model are valid;
     L4@L3   : L4 on exactly the L3 pixel-months (isolates the effect of L3 coverage).
   Domains: golfo_total, golfo_costa_10km, golfo_costa (25 km), golfo_oceano, poligono_manuscrito, and
   fixed-pixel versions of the two coastal strips (pixels with L3 data in >= 90 % / 100 % of months).
3. Decomposition of the manuscript's 2016-05 step (manuscript convention: linear spatial mean over the
   valid pixels of the polygon, log10, forced step with month effects over the whole record):
     total     = step of L3 (pixels where the model is also valid);
     product   = total - step of the model sampled on the L3 pixel-months (left in L3 - model);
     coverage  = step of the model on the L3 pixel-months - step of the model on all its pixels;
     model     = step of the model on all its pixels (single-sensor estimate of the real change).

Usage:
  python scripts/l3_02_compare.py --pred modisa=<predict_modisa_...nc> --pred viirsn=<predict_viirsn_...nc>
         [--l3 <raw>/globcolour_l3_pft_4km_monthly.nc] [--out <results>/l3_compare] [--end-manuscript 2024-12]
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from goc_pft import manuscript_metrics as mm
from goc_pft.config import load_config
from goc_pft.homogeneity import deseasonalize, difference_breaks, pettitt, regional_series
from goc_pft.io import open_pft
from goc_pft.masks import domain_masks

DATES = ["2012-05", "2016-05", "2018-05"]
DOMAINS = ["golfo_total", "golfo_costa_10km", "golfo_costa", "golfo_oceano", "poligono_manuscrito"]
MODELS = ["dnn", "glm_sst"]


def nw_trend(y: pd.Series) -> dict:
    import statsmodels.api as sm

    y = y.dropna()
    t = (y.index.year - y.index.year[0]) + (y.index.month - y.index.month[0]) / 12.0
    f = sm.OLS(y.values, sm.add_constant(np.asarray(t, float))).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    return {"trend_log10_decade": 10 * f.params[1], "trend_p_nw": f.pvalues[1]}


def lin_mean_log(da: xr.DataArray) -> pd.Series:
    """Manuscript convention: unweighted spatial mean in mg m-3 of the valid pixels, then log10."""
    s = da.mean(("lat", "lon")).to_series()
    s.index = pd.to_datetime(s.index)
    return np.log10(s.where(s > 0))


def fixed_pixel_domains(doms: dict, n_valid: xr.DataArray) -> dict:
    frac = (n_valid > 0).mean("time")
    out = {}
    for base, tag in (("golfo_costa_10km", "costa10"), ("golfo_costa", "costa25")):
        out[f"{tag}_fijos90"] = doms[base] & (frac >= 0.9)
        out[f"{tag}_fijos100"] = doms[base] & (frac >= 1.0)
    return out


def l3_vs_l4(L3, L4, doms, pfts, out):
    rows, stab, cov, series = [], [], [], {}
    days = pd.DatetimeIndex(L3.time.values).days_in_month.values
    for name, dm in doms.items():
        water = dm & L4[pfts[0]].notnull().any("time")
        npx = int(water.sum())
        n = L3["n_valid_days"].where(water)
        cov.append(pd.DataFrame({"domain": name, "n_pixels": npx,
                                 "pct_valid_pixel_days": 100 * n.sum(("lat", "lon")).values / (npx * days),
                                 "pct_pixels_with_data": 100 * (n > 0).sum(("lat", "lon")).values / npx},
                                index=pd.DatetimeIndex(L3.time.values, name="time")))
        for p in pfts:
            common = dm & L3[p].notnull() & L4[p].notnull()
            s3, s4 = regional_series(L3[p].where(common)), regional_series(L4[p].where(common))
            series[(name, p, "L3")], series[(name, p, "L4")] = s3, s4
            t = difference_breaks(s3, s4, DATES)
            t.insert(0, "pft", p); t.insert(0, "domain", name)
            rows.append(t)
            pre = deseasonalize((s3 - s4).dropna())[:"2016-04"]
            pt = pettitt(pre)
            stab.append({"domain": name, "pft": p, "pettitt_pre2016": f"{pd.Timestamp(pt['change_time']):%Y-%m}",
                         "pettitt_step": pt.get("step"), "pettitt_p_adj": pt.get("p_adj"), **nw_trend(pre),
                         "mean_diff_pre2016": float((s3 - s4)[:"2016-04"].mean())})
    breaks = pd.concat(rows, ignore_index=True)
    breaks.to_csv(out / "l3_minus_l4_breaks.csv", index=False)
    stab = pd.DataFrame(stab)
    stab.to_csv(out / "l3_minus_l4_stability_pre2016.csv", index=False)
    cov = pd.concat(cov)
    cov.to_csv(out / "l3_coverage.csv")
    pd.DataFrame(series).to_csv(out / "l3_l4_regional_series.csv")

    fig, ax = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    for p in ["DIATO", "GREEN", "PICO", "PROCHLO"]:
        d = series[("golfo_total", p, "L3")] - series[("golfo_total", p, "L4")]
        ax[0].plot(d.index, d.values, lw=0.9, label=p)
        d = series[("golfo_costa_10km", p, "L3")] - series[("golfo_costa_10km", p, "L4")]
        ax[1].plot(d.index, d.values, lw=0.9, label=p)
    for name in ["golfo_total", "golfo_costa_10km"]:
        c = cov[cov.domain == name]
        ax[2].plot(c.index, c["pct_valid_pixel_days"], lw=0.9, label=f"{name}: % valid pixel-days")
    ax[0].set_ylabel("L3 − L4, Gulf (log10)"); ax[1].set_ylabel("L3 − L4, coast ≤ 10 km")
    ax[2].set_ylabel("% valid (L3, DIATO)")
    for a in ax:
        for d in DATES:
            a.axvline(pd.Timestamp(d), color="0.5", ls="--", lw=0.8)
        a.legend(fontsize=7, ncol=4)
    fig.tight_layout(); fig.savefig(out / "fig_l3_minus_l4.png", dpi=150); plt.close(fig)
    return breaks, stab, cov


def versus_models(label, pred, L3, L4, doms, pfts, out):
    rows = []
    for p in pfts:
        for k in MODELS:
            v = f"{p}_{k}"
            if v not in pred:
                continue
            M = pred[v].load()
            for name, dm in doms.items():
                base = dm & M.notnull() & L4[p].notnull()
                on3 = base & L3[p].notnull()
                for ref, R, mask in (("L4", L4[p], base), ("L3", L3[p], on3), ("L4@L3", L4[p], on3)):
                    t = difference_breaks(regional_series(R.where(mask)), regional_series(M.where(mask)), DATES)
                    t.insert(0, "reference", ref); t.insert(0, "model", k); t.insert(0, "pft", p)
                    t.insert(0, "domain", name); t.insert(0, "sensor", label)
                    rows.append(t)
    res = pd.concat(rows, ignore_index=True)
    res.to_csv(out / f"diff_breaks_l3_l4_{label}.csv", index=False)
    return res


def decomposition(label, pred, L3, pfts, poly, end, out):
    rows = []
    t0 = pd.Timestamp(pred.time.values[0])
    for p in pfts:
        for k in MODELS:
            v = f"{p}_{k}"
            if v not in pred:
                continue
            M = pred[v].sel(time=slice(None, end)).load().where(poly)
            G = L3[p].sel(time=M.time).where(poly)
            mv = M.notnull()
            on3 = mv & G.notnull()
            series = {"L3_all": lin_mean_log(G), "L3": lin_mean_log(G.where(mv)),
                      "model_on_L3": lin_mean_log(M.where(on3)), "model_all": lin_mean_log(M)}
            for d in DATES:
                if pd.Timestamp(d) <= t0 + pd.DateOffset(months=12):
                    continue
                st = {s: mm.forced_step(x, d) for s, x in series.items()}
                rows.append({"sensor": label, "pft": p, "model": k, "date": d,
                             "period": f"{t0:%Y-%m}..{pd.Timestamp(M.time.values[-1]):%Y-%m}",
                             "total_L3_all_pixels": st["L3_all"]["step_log10"],
                             "total_L3": st["L3"]["step_log10"],
                             "product_L3_minus_model": st["L3"]["step_log10"] - st["model_on_L3"]["step_log10"],
                             "coverage": st["model_on_L3"]["step_log10"] - st["model_all"]["step_log10"],
                             "model_all_pixels": st["model_all"]["step_log10"],
                             "model_all_ci": f"[{st['model_all']['ci_lo']:+.3f}, {st['model_all']['ci_hi']:+.3f}]",
                             "p_model_all": st["model_all"]["p_nw"]})
    res = pd.DataFrame(rows)
    res.to_csv(out / f"decomposition_manuscript_steps_{label}.csv", index=False)
    return res


def manuscript_series_steps(L3, L4, pfts, poly, end, out):
    """Steps of L3 and L4 alone with the manuscript's method (polygon, linear mean, whole record)."""
    rows = []
    for p in pfts:
        for ref, R in (("L3", L3[p]), ("L4", L4[p])):
            s = lin_mean_log(R.sel(time=slice("2002-07", end)).where(poly))
            for d in DATES:
                rows.append({"pft": p, "product": ref, **mm.forced_step(s, d)})
            cp = mm.change_points(s, n_perm=200)
            rows.append({"pft": p, "product": ref, "date": "search", "step_log10": cp["step_log10"],
                         "factor": cp["step_factor"], "p_nw": cp["step_p_perm"],
                         "ci_lo": np.nan, "ci_hi": np.nan, "n": len(s.dropna()),
                         "step_date": cp["step_date"], "pettitt_date": cp["pettitt_date"]})
    res = pd.DataFrame(rows)
    res.to_csv(out / "manuscript_method_steps_L3_L4.csv", index=False)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--l3", default=None)
    ap.add_argument("--pred", nargs="*", default=[], help="SENSOR=predictions.nc")
    ap.add_argument("--out", default=None)
    ap.add_argument("--end-manuscript", default="2024-12")
    a = ap.parse_args()
    cfg = load_config(a.config)
    pfts = [p for p in cfg["pft"]["variables"]]
    out = Path(a.out) if a.out else cfg["paths"]["results"] / "l3_compare"
    out.mkdir(parents=True, exist_ok=True)
    l3_file = a.l3 or Path(cfg["paths"]["raw"]) / "globcolour_l3_pft_4km_monthly.nc"

    L4 = open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"]).load()
    L3 = xr.open_dataset(l3_file).reindex(lat=L4.lat, lon=L4.lon, method="nearest", tolerance=1e-3)
    L3 = L3.sel(time=L4.time.values[(L4.time.values >= L3.time.values[0]) & (L4.time.values <= L3.time.values[-1])]).load()
    L4 = L4.sel(time=L3.time)
    doms_all = domain_masks(L4, cfg["domains"], pfts)
    doms = {k: doms_all[k] for k in DOMAINS}
    doms.update(fixed_pixel_domains(doms_all, L3["n_valid_days"]))
    pd.Series({k: int(v.sum()) for k, v in doms.items()}, name="n_pixels").to_csv(out / "domains_pixels.csv")
    poly = doms_all["poligono_manuscrito"]

    print("L3 vs L4 ...", flush=True)
    l3_vs_l4(L3, L4, doms, pfts, out)
    print("manuscript-method steps of L3 and L4 ...", flush=True)
    manuscript_series_steps(L3, L4, pfts, poly, a.end_manuscript, out)
    for item in a.pred:
        label, _, f = item.partition("=")
        pred = xr.open_dataset(f)
        pred = pred.sel(time=[t for t in pred.time.values if t in set(L3.time.values)])
        print(f"{label}: versus models ...", flush=True)
        versus_models(label, pred, L3.sel(time=pred.time), L4.sel(time=pred.time), doms, pfts, out)
        print(f"{label}: decomposition ...", flush=True)
        decomposition(label, pred, L3, pfts, poly, a.end_manuscript, out)
    print(f"Results in {out}")


if __name__ == "__main__":
    main()
