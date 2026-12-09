"""Which extra inputs help the network? Ablation of coordinates, SST and the Gulf/Pacific flag.

Each variant is the configured DNN (eof_pft.dnn) plus some of:
  coords = scaled lat/lon, sst = monthly SST of the same sensor, gulf = 1 Gulf / 0 Pacific.
All variants are trained on the same period with the same seeds and scored on an
independent period (default: pilot train year -> pilot test year).

Besides overall skill, the script reports how much of the residual variance is a
persistent per-pixel pattern (`frac_pixel_persistent`): the pilot showed that
the PROKAR error is mostly such a pattern (Pacific vs Gulf).

Example: python scripts/eof_04_dnn_inputs.py --members 3
Outputs (results/<train tag>_dnn_inputs/): transfer.csv, residual_structure.csv,
fig_residual_<PFT>.png; models/<train tag>_dnn_inputs.joblib (usable by
eof_03_predict_compare.py --model-tag <train tag>_dnn_inputs).
"""

import argparse
import time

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
from goc_pft.dnn import DNNPFT
from goc_pft.io import open_pft, select_period
from goc_pft.masks import build_mask
from goc_pft.rrs import align_to

VARIANTS = {
    "base": {},
    "coords": {"use_coords": True},
    "sst": {"use_sst": True},
    "gulf": {"use_gulf": True},
    "all": {"use_coords": True, "use_sst": True, "use_gulf": True},
}


def table(cfg, sensor, pfts, start, end):
    teacher = select_period(open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"]), start, end)
    rrs = xr.open_dataset(cfg["eof_pft"]["sensors"][sensor]["file"])["Rrs"].sel(time=slice(start, end))
    rrs = align_to(rrs, teacher)
    df, rcols = pilot.build_table(rrs, teacher, pfts, build_mask(teacher, cfg["region"]))
    return add_covariates(df, cfg, sensor, teacher, sst=True, gulf=True), rcols


def residual_structure(df, pred, pfts):
    """Share of residual variance that is a per-pixel mean (persistent) or a per-month mean."""
    rows = []
    for p in pfts:
        r = pd.Series(pred[f"yhat_{p}"].to_numpy() - df[f"y_{p}"].to_numpy(), index=df.index)
        ok = r.notna()
        r, d = r[ok], df.loc[ok]
        pix = r.groupby([d["lat"], d["lon"]]).transform("mean")
        mon = r.groupby(d["time"]).transform("mean")
        rows.append({"pft": p, "resid_var": r.var(), "frac_pixel_persistent": pix.var() / r.var(),
                     "frac_monthly_mean": mon.var() / r.var(),
                     "bias_pacific": r[d["gulf"] == 0].mean(), "bias_gulf": r[d["gulf"] == 1].mean()})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default=None)
    ap.add_argument("--pfts", nargs="*")
    ap.add_argument("--train", nargs=2, metavar=("START", "END"))
    ap.add_argument("--test", nargs=2, metavar=("START", "END"))
    ap.add_argument("--variants", nargs="*", default=list(VARIANTS), choices=list(VARIANTS))
    ap.add_argument("--members", type=int, default=3, help="Ensemble members per variant")
    ap.add_argument("--maps", nargs="*", default=["PROKAR", "PROCHLO", "PICO"], help="PFTs for residual maps")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ecfg = {**cfg["eof_pft"], "_region": cfg["region"]}
    sensor = args.sensor or ecfg["sensor"]
    pfts = args.pfts or cfg["pft"]["variables"]
    y0, y1 = ecfg["pilot"]["train_year"], ecfg["pilot"]["test_year"]
    tr0, tr1 = args.train or (f"{y0}-01", f"{y0}-12")
    te0, te1 = args.test or (f"{y1}-01", f"{y1}-12")
    tag = f"eof_{sensor}_{tr0}_{tr1}_dnn_inputs"
    out = cfg["paths"]["results"] / tag
    out.mkdir(parents=True, exist_ok=True)

    df, rcols = table(cfg, sensor, pfts, tr0, tr1)
    df_t, _ = table(cfg, sensor, pfts, te0, te1)
    print(f"Train {tr0}..{tr1}: {len(df):,} rows; test {te0}..{te1}: {len(df_t):,} rows")

    models, transfer, structure, preds = {}, [], [], {}
    for v in args.variants:
        vcfg = {**ecfg, "dnn": {**ecfg.get("dnn", {}), "use_coords": False, "use_sst": False, "use_gulf": False,
                                **VARIANTS[v]}}
        t0 = time.time()
        m = DNNPFT(pfts, vcfg, cfg["model"], members=args.members).fit(df, rcols)
        models[f"dnn_{v}"] = m
        t = pilot.transfer(m, df_t, rcols, pfts)
        t.insert(0, "variant", v)
        transfer.append(t)
        preds[v] = m.predict(df_t, rcols)
        structure += [{"variant": v, **r} for r in residual_structure(df_t, preds[v], pfts)]
        a = t[t["month"] == "all"].set_index("pft")
        print(f"  {v:7s} ({time.time() - t0:5.0f} s)  R2 " +
              " ".join(f"{p}={a.loc[p, 'r2']:.3f}" for p in pfts if p in a.index))

    transfer = pd.concat(transfer, ignore_index=True)
    transfer.to_csv(out / "transfer.csv", index=False)
    structure = pd.DataFrame(structure)
    structure.to_csv(out / "residual_structure.csv", index=False)
    cfg["paths"]["models"].mkdir(parents=True, exist_ok=True)
    joblib.dump({"rcols": rcols, "pfts": pfts, "models": models}, cfg["paths"]["models"] / f"{tag}.joblib")

    for p in [p for p in args.maps if p in pfts]:
        fig, axs = plt.subplots(1, len(preds), figsize=(3.6 * len(preds), 4.2), squeeze=False)
        for a, (v, pr) in zip(axs[0], preds.items()):
            r = (pr[f"yhat_{p}"] - df_t[f"y_{p}"]).groupby([df_t["lat"], df_t["lon"]]).mean().to_xarray()
            r.plot(ax=a, cmap="RdBu_r", vmin=-0.3, vmax=0.3, add_colorbar=a is axs[0, -1])
            a.set_title(f"{v}", fontsize=9)
            a.set_xlabel("")
            a.set_ylabel("")
        fig.suptitle(f"{p}: mean residual (model - teacher, log10), {te0}..{te1}")
        fig.tight_layout()
        fig.savefig(out / f"fig_residual_{p}.png", dpi=110)
        plt.close(fig)

    allm = transfer[transfer["month"] == "all"]
    print(allm.pivot(index="pft", columns="variant", values="r2")[args.variants].round(3).to_string())
    print(structure.pivot(index="pft", columns="variant", values="frac_pixel_persistent")[args.variants]
          .round(2).to_string())
    print(f"Results in {out}")


if __name__ == "__main__":
    main()
