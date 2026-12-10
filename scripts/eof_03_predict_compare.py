"""Apply the trained models to the uncertain period and compare them with GlobColour.

For each month with single-sensor Rrs, every model (glm = Xi et al. 2020 EOF
approach, rf, dnn; plus the models of --extra-model-tag, e.g. glm/rf with SST)
predicts all PFTs once. The comparison is then repeated for each domain
(config `domains`: whole box, Gulf polygon, coastal and oceanic Gulf), each in
its own subfolder, on the pixel-months where all series are valid:

* per-series forced-break tests at the known transition dates (deseasonalized);
* tests on the difference GlobColour - model (raw and deseasonalized): forced
  breaks at each known date and Pettitt, with p adjusted for lag-1
  autocorrelation (n_eff = n (1 - r1) / (1 + r1)). Natural variability shared
  by GlobColour and the single-sensor model cancels in the difference, so a step
  left in it is a change of GlobColour relative to the single-sensor series.

Example:
  python scripts/eof_03_predict_compare.py --model-tag eof_modisa_2012-05_2015-04 \
      --extra-model-tag eof_modisa_2012-05_2015-04_sst:_sst --period 2014-05 2021-12

Outputs (results/<model tag>/):
  predict_<sensor>_<start>_<end>.nc         PFT maps per model (mg m-3) + DNN sd (log10)
  compare_breaks_diff_domains.csv           difference tests, all domains
  <domain>/compare_regional_series.csv      regional log10 means per series (+ DNN median sd)
  <domain>/compare_breaks.csv               forced-break tests per PFT and series
  <domain>/compare_breaks_diff.csv          tests on GlobColour - model per PFT and model
  <domain>/fig_compare_<PFT>.png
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
from goc_pft.covariates import add_covariates, needed_by_models
from goc_pft.homogeneity import deseasonalize, difference_breaks, forced_break, regional_series
from goc_pft.io import open_pft, select_period, write_netcdf
from goc_pft.masks import build_mask, domain_masks
from goc_pft.rrs import align_to


def to_grid(values: pd.Series, df: pd.DataFrame, like: xr.DataArray) -> xr.DataArray:
    s = pd.Series(values.to_numpy(), index=pd.MultiIndex.from_frame(df[["time", "lat", "lon"]]))
    return s.to_xarray().reindex_like(like)


def load_models(cfg: dict, tag: str, extra: list[str]) -> tuple[list[str], list[str], dict]:
    """Main bundle plus extra bundles given as TAG:SUFFIX (their models are renamed <kind><suffix>)."""
    bundle = joblib.load(cfg["paths"]["models"] / f"{tag}.joblib")
    rcols, pfts, models = bundle["rcols"], bundle["pfts"], dict(bundle["models"])
    for item in extra:
        etag, _, suffix = item.partition(":")
        b = joblib.load(cfg["paths"]["models"] / f"{etag}.joblib")
        if b["rcols"] != rcols or b["pfts"] != pfts:
            raise ValueError(f"{etag}: bands or PFTs differ from {tag}")
        for k, m in b["models"].items():
            models[f"{k}{suffix or '_' + etag}"] = m
    return rcols, pfts, models


def compare_domain(name, dmask, merged, pred_ds, pfts, models, cfg, out_root) -> pd.DataFrame:
    out = out_root / name
    out.mkdir(parents=True, exist_ok=True)
    breaks_cfg = cfg["periods"]["known_breaks"]
    window = cfg["homogeneity"].get("window_months", 24)
    series_rows, break_rows, diff_rows = {}, [], []
    for p in pfts:
        fields = {"globcolour": merged[p], **{k: pred_ds[f"{p}_{k}"] for k in models}}
        common = dmask & xr.concat([f.notnull() for f in fields.values()], dim="s").all("s")
        for label, f in fields.items():
            s = regional_series(f.where(common))
            series_rows[(p, label)] = s
            anom = deseasonalize(s)
            for d in breaks_cfg:
                break_rows.append({"pft": p, "series": label, **forced_break(anom, d, window)})
        for k in models:
            t = difference_breaks(series_rows[(p, "globcolour")], series_rows[(p, k)], breaks_cfg, window)
            t.insert(0, "model", k)
            t.insert(0, "pft", p)
            diff_rows.append(t)
        sd_name = f"{p}_dnn_sd_log10"
        if sd_name in pred_ds:
            series_rows[(p, "dnn_median_sd")] = pred_ds[sd_name].where(common).median(("lat", "lon")).to_series()

    series = pd.DataFrame(series_rows)
    series.to_csv(out / "compare_regional_series.csv")
    pd.DataFrame(break_rows).to_csv(out / "compare_breaks.csv", index=False)
    diff = pd.concat(diff_rows, ignore_index=True)
    diff.insert(0, "domain", name)
    diff.insert(1, "n_pixels", int(dmask.sum()))
    diff.to_csv(out / "compare_breaks_diff.csv", index=False)

    pett = diff[(diff["test"] == "pettitt") & diff["deseasonalized"]].set_index(["pft", "model"])["date"]
    for p in pfts:
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
        for label in ["globcolour", *models]:
            s = series[(p, label)]
            a1.plot(s.index, s.values, lw=1.4 if label == "globcolour" else 1.0,
                    color="k" if label == "globcolour" else None, label=label)
            if label != "globcolour":
                a2.plot(s.index, series[(p, "globcolour")].values - s.values, lw=1.0, label=f"globcolour - {label}")
        if (p, "dnn_median_sd") in series and (p, "dnn") in series:
            s, sd = series[(p, "dnn")], series[(p, "dnn_median_sd")]
            a1.fill_between(s.index, s - sd, s + sd, alpha=0.15, label="dnn ±1 sd (median pixel)")
        for ax in (a1, a2):
            for d in breaks_cfg:
                ax.axvline(pd.Timestamp(d), color="0.5", ls="--", lw=0.8)
        if (p, "dnn") in pett.index and pd.notna(pett[(p, "dnn")]):
            a2.axvline(pd.Timestamp(pett[(p, "dnn")]), color="C3", ls=":", lw=1.0, label="Pettitt (globcolour - dnn)")
        a2.axhline(0, color="0.3", lw=0.6)
        a1.set_ylabel(f"{p} log10 regional mean")
        a2.set_ylabel("globcolour - model")
        a1.set_title(f"{p} — {name} ({int(dmask.sum()):,} px)", fontsize=9)
        a1.legend(fontsize=7, ncol=3)
        a2.legend(fontsize=7, ncol=2)
        fig.tight_layout()
        fig.savefig(out / f"fig_compare_{p}.png", dpi=150)
        plt.close(fig)
    return diff


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default=None)
    ap.add_argument("--model-tag", default=None, help="Default: eof_<sensor>_<pilot train year>")
    ap.add_argument("--extra-model-tag", nargs="*", default=[],
                    help="More bundles as TAG:SUFFIX, e.g. eof_modisa_2012-05_2015-04_sst:_sst")
    ap.add_argument("--period", nargs=2, default=["2015-01", "2018-12"], metavar=("START", "END"))
    ap.add_argument("--domains", nargs="*", help="Domains to compare (default: domains.run + coast-km sensitivity)")
    ap.add_argument("--models", nargs="*", default=None,
                    help="Only these models (names after renaming, e.g. dnn glm glm_sst rf_sst)")
    ap.add_argument("--reuse-predictions", action="store_true",
                    help="Load predict_<sensor>_<start>_<end>.nc if it has every model instead of predicting again")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ecfg = cfg["eof_pft"]
    sensor = args.sensor or ecfg["sensor"]
    y = ecfg["pilot"]["train_year"]
    tag = args.model_tag or f"eof_{sensor}_{y}-01_{y}-12"
    rcols, pfts, models = load_models(cfg, tag, args.extra_model_tag)
    if args.models:
        missing = set(args.models) - set(models)
        if missing:
            raise ValueError(f"Unknown models {sorted(missing)}; available: {sorted(models)}")
        models = {k: models[k] for k in args.models}
    start, end = args.period
    out = cfg["paths"]["results"] / tag
    out.mkdir(parents=True, exist_ok=True)
    pred_file = out / f"predict_{sensor}_{start}_{end}.nc"

    merged = select_period(open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"]), start, end)
    pred_ds = None
    if args.reuse_predictions and pred_file.exists():
        pred_ds = xr.open_dataset(pred_file)
        if all(f"{p}_{k}" in pred_ds for p in pfts for k in models):
            pred_ds = pred_ds.load()
            print(f"Reusing {pred_file}")
        else:
            pred_ds = None
    if pred_ds is None:
        rrs = xr.open_dataset(ecfg["sensors"][sensor]["file"])["Rrs"].sel(time=slice(start, end))
        rrs = align_to(rrs, merged)
        df, cols = pilot.build_table(rrs, None, pfts, build_mask(merged, cfg["region"]))
        if cols != rcols:
            raise ValueError(f"Bands {cols} differ from the training bands {rcols}")
        use_sst, use_gulf = needed_by_models(models.values())
        if use_sst or use_gulf:
            df = add_covariates(df, cfg, sensor, merged, sst=use_sst, gulf=use_gulf)
        print(f"{start}..{end}: {len(df):,} pixel-months with complete spectra", flush=True)
        pred_ds = xr.Dataset()
        for k, m in models.items():
            pred = m.predict(df, rcols)
            for p in pfts:
                pred_ds[f"{p}_{k}"] = (10 ** to_grid(pred[f"yhat_{p}"], df, merged[p])).astype("float32")
                if f"sd_{p}" in pred:
                    pred_ds[f"{p}_{k}_sd_log10"] = to_grid(pred[f"sd_{p}"], df, merged[p]).astype("float32")
                if f"sd_epi_{p}" in pred:  # ensemble spread only (extrapolation diagnostic)
                    pred_ds[f"{p}_{k}_sd_epi_log10"] = to_grid(pred[f"sd_epi_{p}"], df, merged[p]).astype("float32")
            print(f"  {k}: predicted", flush=True)
        pred_ds.attrs.update({"model_tag": tag, "sensor": sensor, "teacher": "GlobColour merged PFT",
                              "models": " ".join(models)})
        write_netcdf(pred_ds, pred_file)

    doms = domain_masks(open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"]), cfg["domains"], pfts)
    names = args.domains or [*cfg["domains"].get("run", ["caja_completa"]),
                             *[k for k in doms if k.endswith("km")]]
    all_diff = []
    for name in names:
        dmask = doms[name] & build_mask(merged, cfg["region"])
        all_diff.append(compare_domain(name, dmask, merged, pred_ds, pfts, models, cfg, out))
        print(f"  domain {name}: {int(dmask.sum()):,} px done", flush=True)
    diff = pd.concat(all_diff, ignore_index=True)
    diff.to_csv(out / "compare_breaks_diff_domains.csv", index=False)

    view = diff[(diff["model"].isin(["dnn", "glm"])) & diff["deseasonalized"]]
    view = view.assign(date=pd.to_datetime(view["date"]).dt.strftime("%Y-%m"))
    print(view[["domain", "pft", "model", "test", "date", "step", "p", "p_adj"]].round(3).to_string(index=False))
    print(f"Results in {out}")


if __name__ == "__main__":
    main()
