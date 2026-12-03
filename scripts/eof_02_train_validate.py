"""Train and validate the single-sensor EOF-PFT model against the GlobColour merged PFTs.

Pilot (default): train on eof_pft.pilot.train_year, test transfer on test_year.
Full overlap:    --train 2012-05 2015-04 --test 2015-05 2016-04

Checks
  - cross-validation inside the training period (random 70/30, leave-one-month-out, spatial blocks)
  - learning curve: test skill vs training size (convergence)
  - bootstrap stability of the EOF loadings
  - transfer to an independent test period, overall and per month

Outputs (results/eof_<sensor>_<train>/): cv_folds.csv, cv_summary.csv, learning_curve.csv,
eof_stability.csv, eof_modes.csv, glm_terms.csv, transfer.csv, fig_learning_curve.png,
fig_transfer_scatter.png, and the final models (models/eof_<sensor>_<train>.joblib)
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
from goc_pft.io import open_pft, select_period
from goc_pft.masks import build_mask
from goc_pft.rrs import align_to
from goc_pft.validation import summarize


def period(arg, year):
    return (arg[0], arg[1]) if arg else (f"{year}-01", f"{year}-12")


def load(cfg, sensor, pfts, start, end):
    teacher = select_period(open_pft(cfg["paths"]["merged_file"], pfts, cfg["region"]), start, end)
    rrs = xr.open_dataset(cfg["eof_pft"]["sensors"][sensor]["file"])["Rrs"].sel(time=slice(start, end))
    rrs = align_to(rrs, teacher)
    return rrs, teacher


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default=None)
    ap.add_argument("--pfts", nargs="*")
    ap.add_argument("--train", nargs=2, metavar=("START", "END"))
    ap.add_argument("--test", nargs=2, metavar=("START", "END"))
    ap.add_argument("--skip-cv", action="store_true", help="Only fit, learning curve and transfer")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ecfg, mcfg, vcfg = cfg["eof_pft"], cfg["model"], cfg["validation"]
    sensor = args.sensor or ecfg["sensor"]
    pfts = args.pfts or cfg["pft"]["variables"]
    tr0, tr1 = period(args.train, ecfg["pilot"]["train_year"])
    te0, te1 = period(args.test, ecfg["pilot"]["test_year"])
    lo, hi = ecfg["teacher_period"]
    for d in (tr0, tr1, te0, te1):
        if not (pd.Timestamp(lo) <= pd.Timestamp(d) <= pd.Timestamp(hi) + pd.offsets.MonthEnd(0)):
            print(f"WARNING: {d} is outside the teacher period {lo}..{hi}")

    tag = f"eof_{sensor}_{tr0}_{tr1}"
    out = cfg["paths"]["results"] / tag
    out.mkdir(parents=True, exist_ok=True)

    rrs, teacher = load(cfg, sensor, pfts, tr0, tr1)
    mask = build_mask(teacher, cfg["region"])
    df, rcols = pilot.build_table(rrs, teacher, pfts, mask)
    print(f"Train {tr0}..{tr1}: {len(df):,} pixel-months, bands {rcols}")

    if not args.skip_cv:
        folds = []
        for scheme in vcfg["schemes"]:
            cv = pilot.cross_validate(df, rcols, pfts, ecfg, mcfg, vcfg, scheme)
            folds.append(cv)
            print(f"  CV {scheme}: done ({cv['fold'].nunique()} folds)")
        folds = pd.concat(folds, ignore_index=True)
        folds.to_csv(out / "cv_folds.csv", index=False)
        summary = summarize(folds.rename(columns={"model": "kind"}))
        summary.to_csv(out / "cv_summary.csv", index=False)

    lc = pilot.learning_curve(df, rcols, pfts, ecfg, mcfg, vcfg)
    lc.to_csv(out / "learning_curve.csv", index=False)
    pilot.eof_stability(df, rcols, ecfg, mcfg.get("random_state", 42)).to_csv(out / "eof_stability.csv", index=False)

    final = {k: pilot.EOFPFT(pfts, ecfg, mcfg, k).fit(df, rcols) for k in pilot.kinds(ecfg)}
    pilot.eof_summary(final["glm"], rcols).to_csv(out / "eof_modes.csv")
    pilot.glm_terms(final["glm"]).to_csv(out / "glm_terms.csv", index=False)
    models_dir = cfg["paths"]["models"]
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"rcols": rcols, "pfts": pfts, "models": final}, models_dir / f"{tag}.joblib")

    rrs_t, teacher_t = load(cfg, sensor, pfts, te0, te1)
    df_t, _ = pilot.build_table(rrs_t, teacher_t, pfts, build_mask(teacher_t, cfg["region"]))
    tr_rows = []
    for k, m in final.items():
        t = pilot.transfer(m, df_t, rcols, pfts)
        t.insert(0, "model", k)
        tr_rows.append(t)
    transfer = pd.concat(tr_rows, ignore_index=True)
    transfer.to_csv(out / "transfer.csv", index=False)

    # Figures
    agg = lc.groupby(["model", "pft", "n_train"])["rmsd_log"].mean().reset_index()
    fig, ax = plt.subplots(1, len(final), figsize=(5 * len(final), 3.5), squeeze=False, sharey=True)
    for a, (k, g) in zip(ax[0], agg.groupby("model")):
        for p, gp in g.groupby("pft"):
            a.plot(gp["n_train"], gp["rmsd_log"], marker="o", ms=3, label=p)
        a.set_xscale("log")
        a.set_title(f"{k}: learning curve")
        a.set_xlabel("training pixel-months")
        a.set_ylabel("test RMSD (log10)")
    ax[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "fig_learning_curve.png", dpi=150)

    pred = final["glm"].predict(df_t, rcols)
    n = len(pfts)
    cols = min(n, 3)
    fig, axs = plt.subplots(int(np.ceil(n / cols)), cols, figsize=(3.6 * cols, 3.4 * np.ceil(n / cols)), squeeze=False)
    for a, p in zip(axs.ravel(), pfts):
        y, yh = df_t[f"y_{p}"], pred[f"yhat_{p}"]
        ok = np.isfinite(y) & np.isfinite(yh)
        a.hexbin(y[ok], yh[ok], gridsize=60, bins="log", mincnt=1)
        lims = [np.nanpercentile(y[ok], 0.5), np.nanpercentile(y[ok], 99.5)]
        a.plot(lims, lims, "k--", lw=0.8)
        a.set_title(p)
        a.set_xlabel("merged log10 (teacher)")
        a.set_ylabel("EOF-GLM log10")
    for a in axs.ravel()[n:]:
        a.set_axis_off()
    fig.suptitle(f"Transfer {te0}..{te1}")
    fig.tight_layout()
    fig.savefig(out / "fig_transfer_scatter.png", dpi=150)

    cols = ["model", "pft", "n", "r2", "rmsd_log", "bias_log", "mdapd_pct"]
    print(transfer[transfer["month"] == "all"][cols].to_string(index=False))
    print(f"Results in {out}")


if __name__ == "__main__":
    main()
