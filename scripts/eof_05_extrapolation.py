"""Extrapolation control of the single-sensor models outside the training period.

Per month, inside a domain (default: the manuscript polygon):
  * fraction of pixels whose first --n-eof EOF scores (basis of the trained glm) or SST fall outside
    the 0.5-99.5 percentile range of the training pixel-months;
  * median epistemic sd of the DNN (spread of the ensemble means, log10) per PFT, read from the
    predictions file of eof_03_predict_compare.py (<PFT>_dnn_sd_epi_log10).
A month is flagged when its out-of-range fraction or its median DIATO epistemic sd exceeds the
largest monthly value of the reference period, by default the independent test year 2015-05..2016-04
(out of sample, transfer R2 0.95-0.98). The training months are in-sample (the ensemble agrees on them
by construction), so a training-based threshold is also reported but is stricter than warranted.

Usage:
  python scripts/eof_05_extrapolation.py --config <cfg> --sensor modisa \
      --model-tag eof_modisa_2012-05_2015-04 --pred <predict_modisa_2002-07_2025-12.nc> \
      --period 2002-07 2025-12 [--train 2012-05 2015-04] [--domain poligono_manuscrito]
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
from goc_pft.covariates import add_covariates
from goc_pft.io import open_pft
from goc_pft.masks import build_mask, domain_masks
from goc_pft.rrs import align_to


def features(cfg, sensor, merged, mask, eof, n_eof, start, end):
    rrs = xr.open_dataset(cfg["eof_pft"]["sensors"][sensor]["file"])["Rrs"].sel(time=slice(start, end))
    rrs = align_to(rrs, merged)
    df, cols = pilot.build_table(rrs, None, [], mask)
    df = add_covariates(df, cfg, sensor, merged.sel(time=slice(start, end)), sst=True, gulf=False)
    F = eof.transform(df[cols].to_numpy())[:, :n_eof]
    out = pd.DataFrame(F, columns=[f"EOF{i + 1}" for i in range(F.shape[1])])
    out["sst"] = df["sst"].to_numpy()
    out["time"] = pd.to_datetime(df["time"]).dt.to_period("M").dt.to_timestamp()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default="modisa")
    ap.add_argument("--model-tag", required=True)
    ap.add_argument("--pred", required=True)
    ap.add_argument("--period", nargs=2, default=["2002-07", "2025-12"])
    ap.add_argument("--train", nargs=2, default=["2012-05", "2015-04"])
    ap.add_argument("--ref", nargs=2, default=["2015-05", "2016-04"], help="Reference period for the flags")
    ap.add_argument("--domain", default="poligono_manuscrito")
    ap.add_argument("--n-eof", type=int, default=4)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cfg = load_config(a.config)
    pfts = cfg["pft"]["variables"]
    bundle = joblib.load(cfg["paths"]["models"] / f"{a.model_tag}.joblib")
    eof = bundle["models"]["glm"].eof
    merged = open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"])
    dom = domain_masks(merged, cfg["domains"], pfts)[a.domain] & build_mask(merged, cfg["region"])
    out = cfg["paths"]["results"] / a.model_tag if a.out is None else __import__("pathlib").Path(a.out)

    tr = features(cfg, a.sensor, merged, dom, eof, a.n_eof, *a.train)
    cols = [c for c in tr.columns if c != "time"]
    lo, hi = tr[cols].quantile(0.005), tr[cols].quantile(0.995)

    rows = []
    for y0 in range(int(a.period[0][:4]), int(a.period[1][:4]) + 1):
        s = max(a.period[0], f"{y0}-01"); e = min(a.period[1], f"{y0}-12")
        f = features(cfg, a.sensor, merged, dom, eof, a.n_eof, s, e)
        outside = (f[cols] < lo) | (f[cols] > hi)
        g = pd.DataFrame({"time": f["time"], "out_eof": outside[[c for c in cols if c != "sst"]].any(axis=1),
                          "out_sst": outside["sst"], "out_any": outside.any(axis=1)})
        rows.append(g.groupby("time").mean())
        print(y0, flush=True)
    ex = pd.concat(rows)

    pred = xr.open_dataset(a.pred)
    for p in pfts:
        v = f"{p}_dnn_sd_epi_log10"
        if v in pred:
            ex[f"sd_epi_{p}"] = pred[v].where(dom).median(("lat", "lon")).to_series().reindex(ex.index)
    is_tr = (ex.index >= a.train[0]) & (ex.index <= pd.Timestamp(a.train[1]))
    is_ref = (ex.index >= a.ref[0]) & (ex.index <= pd.Timestamp(a.ref[1]))
    ex["flag_train"] = (ex["out_any"] > ex.loc[is_tr, "out_any"].max()) |         (ex["sd_epi_DIATO"] > ex.loc[is_tr, "sd_epi_DIATO"].max())
    thr_out, thr_sd = ex.loc[is_ref, "out_any"].max(), ex.loc[is_ref, "sd_epi_DIATO"].max()
    ex["flag_out"] = ex["out_any"] > thr_out
    ex["flag_sd"] = ex["sd_epi_DIATO"] > thr_sd
    ex["flag"] = ex["flag_out"] | ex["flag_sd"]
    ex.attrs = {}
    ex.to_csv(out / "extrapolation_by_month.csv")
    print(f"reference max ({a.ref[0]}..{a.ref[1]}): out_any {thr_out:.3f}, sd_epi DIATO {thr_sd:.4f}")
    print("flagged months before 2012-05:", [f"{t:%Y-%m}" for t in ex.index[ex.flag & (ex.index < "2012-05")]])

    fig, ax = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    ax[0].plot(ex.index, 100 * ex["out_eof"], lw=0.8, label=f"EOF1-{a.n_eof} outside")
    ax[0].plot(ex.index, 100 * ex["out_sst"], lw=0.8, label="SST outside")
    ax[0].plot(ex.index, 100 * ex["out_any"], lw=1.2, color="k", label="any")
    ax[0].axhline(100 * thr_out, color="C3", ls=":", lw=0.8, label="reference max")
    ax[0].set_ylabel("% pixels outside\n0.5-99.5 % training range"); ax[0].legend(fontsize=7, ncol=4)
    ax[1].plot(ex.index, ex["sd_epi_DIATO"], lw=0.9, label="DIATO")
    ax[1].axhline(thr_sd, color="C3", ls=":", lw=0.8)
    ax[1].set_ylabel("median epistemic sd\n(log10)")
    for a_ in ax:
        a_.axvspan(pd.Timestamp(a.train[0]), pd.Timestamp(a.train[1]), color="0.9", zorder=0)
        for t in ex.index[ex.flag]:
            a_.axvline(t, color="C1", alpha=0.25, lw=2)
    fig.tight_layout(); fig.savefig(out / "fig_extrapolation.png", dpi=150); plt.close(fig)
    print(f"Wrote {out / 'extrapolation_by_month.csv'}")


if __name__ == "__main__":
    main()
