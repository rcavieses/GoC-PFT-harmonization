"""Apply the trained models to the uncertain period and compare them with GlobColour.

For each month with single-sensor Rrs, every model (glm = Xi et al. 2020 EOF
approach, rf, dnn) predicts all PFTs. Regional series are computed on the
pixel-months where all series are valid, and forced-break tests are run at the
known transition dates (periods.known_breaks) for each series. A model whose
series has no step in May 2016 while GlobColour does supports that the step is
an artifact of the product.

Example: python scripts/eof_03_predict_compare.py --period 2015-01 2018-12

Outputs (results/<model tag>/):
  predict_<sensor>_<start>_<end>.nc   PFT maps per model (mg m-3) + DNN sd (log10)
  compare_regional_series.csv         regional log10 means per series (+ DNN median sd)
  compare_breaks.csv                  forced-break tests per PFT and series
  fig_compare_<PFT>.png
"""

import argparse

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from goc_pft import pilot
from goc_pft.config import load_config
from goc_pft.covariates import add_covariates, needed
from goc_pft.homogeneity import deseasonalize, forced_break, regional_series
from goc_pft.io import open_pft, select_period, write_netcdf
from goc_pft.masks import build_mask
from goc_pft.rrs import align_to


def to_grid(values: pd.Series, df: pd.DataFrame, like: xr.DataArray) -> xr.DataArray:
    s = pd.Series(values.to_numpy(), index=pd.MultiIndex.from_frame(df[["time", "lat", "lon"]]))
    return s.to_xarray().reindex_like(like)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default=None)
    ap.add_argument("--model-tag", default=None, help="Default: eof_<sensor>_<pilot train year>")
    ap.add_argument("--period", nargs=2, default=["2015-01", "2018-12"], metavar=("START", "END"))
    args = ap.parse_args()

    cfg = load_config(args.config)
    ecfg = cfg["eof_pft"]
    sensor = args.sensor or ecfg["sensor"]
    y = ecfg["pilot"]["train_year"]
    tag = args.model_tag or f"eof_{sensor}_{y}-01_{y}-12"
    bundle = joblib.load(cfg["paths"]["models"] / f"{tag}.joblib")
    rcols, pfts, models = bundle["rcols"], bundle["pfts"], bundle["models"]
    start, end = args.period

    merged = select_period(open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"]), start, end)
    rrs = xr.open_dataset(ecfg["sensors"][sensor]["file"])["Rrs"].sel(time=slice(start, end))
    rrs = align_to(rrs, merged)
    mask = build_mask(merged, cfg["region"])
    df, cols = pilot.build_table(rrs, None, pfts, mask)
    if cols != rcols:
        raise ValueError(f"Bands {cols} differ from the training bands {rcols}")
    # Covariates needed by any network in the bundle (each model keeps its own dnn config).
    flags = [needed(m.cfg) for m in models.values() if hasattr(m, "nets")]
    use_sst, use_gulf = any(f[0] for f in flags), any(f[1] for f in flags)
    if use_sst or use_gulf:
        df = add_covariates(df, cfg, sensor, merged, sst=use_sst, gulf=use_gulf)
    print(f"{start}..{end}: {len(df):,} pixel-months with complete spectra")

    pred_ds = xr.Dataset()
    for k, m in models.items():
        pred = m.predict(df, rcols)
        for p in pfts:
            pred_ds[f"{p}_{k}"] = 10 ** to_grid(pred[f"yhat_{p}"], df, merged[p])
            if f"sd_{p}" in pred:
                pred_ds[f"{p}_{k}_sd_log10"] = to_grid(pred[f"sd_{p}"], df, merged[p])
        print(f"  {k}: predicted")
    pred_ds.attrs.update({"model_tag": tag, "sensor": sensor, "teacher": "GlobColour merged PFT"})
    out = cfg["paths"]["results"] / tag
    write_netcdf(pred_ds, out / f"predict_{sensor}_{start}_{end}.nc")

    window = cfg["homogeneity"].get("window_months", 24)
    series_rows, break_rows = {}, []
    for p in pfts:
        fields = {"globcolour": merged[p], **{k: pred_ds[f"{p}_{k}"] for k in models}}
        common = mask & xr.concat([f.notnull() for f in fields.values()], dim="s").all("s")
        for label, f in fields.items():
            s = regional_series(f.where(common))
            series_rows[(p, label)] = s
            anom = deseasonalize(s)
            for d in cfg["periods"]["known_breaks"]:
                break_rows.append({"pft": p, "series": label, **forced_break(anom, d, window)})
        sd_name = f"{p}_dnn_sd_log10"
        if sd_name in pred_ds:
            series_rows[(p, "dnn_median_sd")] = pred_ds[sd_name].where(common).median(("lat", "lon")).to_series()

    series = pd.DataFrame(series_rows)
    series.to_csv(out / "compare_regional_series.csv")
    breaks = pd.DataFrame(break_rows)
    breaks.to_csv(out / "compare_breaks.csv", index=False)

    for p in pfts:
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
        for label in ["globcolour", *models]:
            s = series[(p, label)]
            a1.plot(s.index, s.values, lw=1.4 if label == "globcolour" else 1.0,
                    color="k" if label == "globcolour" else None, label=label)
            if label != "globcolour":
                a2.plot(s.index, s.values - series[(p, "globcolour")].values, lw=1.0, label=f"{label} - globcolour")
        if (p, "dnn_median_sd") in series and (p, "dnn") in series:
            s, sd = series[(p, "dnn")], series[(p, "dnn_median_sd")]
            a1.fill_between(s.index, s - sd, s + sd, alpha=0.15, label="dnn ±1 sd (median pixel)")
        for ax in (a1, a2):
            for d in cfg["periods"]["known_breaks"]:
                ax.axvline(pd.Timestamp(d), color="0.5", ls="--", lw=0.8)
        a2.axhline(0, color="0.3", lw=0.6)
        a1.set_ylabel(f"{p} log10 regional mean")
        a2.set_ylabel("difference")
        a1.legend(fontsize=7, ncol=2)
        a2.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(out / f"fig_compare_{p}.png", dpi=150)
        plt.close(fig)

    print(breaks.round(3).to_string(index=False))
    print(f"Results in {out}")


if __name__ == "__main__":
    main()
