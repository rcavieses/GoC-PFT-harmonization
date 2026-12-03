"""Validation metrics and cross-validation schemes.

All metrics are computed in log10 space except MdAPD (linear units).
Every fold also reports the uncorrected baseline (OLCI vs target) so the
gain of the correction is explicit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, ShuffleSplit

from .model import make_model


def metrics(y_true_log, y_pred_log) -> dict:
    t = np.asarray(y_true_log, dtype=float)
    p = np.asarray(y_pred_log, dtype=float)
    resid = p - t
    ss_res = np.sum(resid**2)
    ss_tot = np.sum((t - t.mean()) ** 2)
    lin_t, lin_p = 10**t, 10**p
    return {
        "n": t.size,
        "r2": 1 - ss_res / ss_tot if ss_tot > 0 else np.nan,
        "pearson_r2": np.corrcoef(t, p)[0, 1] ** 2 if t.size > 1 else np.nan,
        "rmsd_log": np.sqrt(np.mean(resid**2)),
        "bias_log": np.mean(resid),
        "mdapd_pct": 100 * np.median(np.abs(lin_p - lin_t) / lin_t),
    }


def block_ids(lat, lon, size_deg: float) -> np.ndarray:
    """Integer id of the size_deg x size_deg block containing each pixel."""
    ilat = np.floor(np.asarray(lat) / size_deg).astype(int)
    ilon = np.floor(np.asarray(lon) / size_deg).astype(int)
    ilat -= ilat.min()
    ilon -= ilon.min()
    return ilat * (ilon.max() + 1) + ilon


def splits(df: pd.DataFrame, scheme: str, vcfg: dict, seed: int = 42):
    """Yield (train_idx, test_idx) for a validation scheme."""
    if scheme == "random_70_30":
        yield from ShuffleSplit(n_splits=1, test_size=vcfg.get("test_size", 0.3), random_state=seed).split(df)
    elif scheme == "leave_one_month_out":
        yield from LeaveOneGroupOut().split(df, groups=pd.to_datetime(df["time"]).dt.strftime("%Y-%m"))
    elif scheme == "spatial_blocks":
        groups = block_ids(df["lat"], df["lon"], vcfg.get("block_size_deg", 1.0))
        k = min(vcfg.get("n_spatial_folds", 5), np.unique(groups).size)
        yield from GroupKFold(n_splits=k).split(df, groups=groups)
    else:
        raise ValueError(f"Unknown validation scheme: {scheme}")


def cross_validate(df: pd.DataFrame, mcfg: dict, vcfg: dict, scheme: str) -> pd.DataFrame:
    """Per-fold metrics for the corrected field and the uncorrected baseline."""
    feats = mcfg["features"]
    rows = []
    for fold, (tr, te) in enumerate(splits(df, scheme, vcfg, mcfg.get("random_state", 42))):
        model = make_model(mcfg).fit(df.iloc[tr][feats].to_numpy(), df.iloc[tr]["y"].to_numpy())
        test = df.iloc[te]
        pred = model.predict(test[feats].to_numpy())
        for kind, yhat in (("corrected", pred), ("uncorrected", test["log_olci"].to_numpy())):
            rows.append({"scheme": scheme, "fold": fold, "kind": kind, **metrics(test["y"], yhat)})
    return pd.DataFrame(rows)


def summarize(cv: pd.DataFrame) -> pd.DataFrame:
    """Mean and std of each metric across folds."""
    cols = ["r2", "pearson_r2", "rmsd_log", "bias_log", "mdapd_pct"]
    keys = [c for c in ("pft", "scheme", "kind") if c in cv.columns]
    out = cv.groupby(keys)[cols].agg(["mean", "std"])
    out.columns = [f"{m}_{s}" for m, s in out.columns]
    return out.reset_index()
