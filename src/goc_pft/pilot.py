"""Single-sensor EOF-PFT model trained against the GlobColour merged PFTs.

One EOF basis is fitted on the training spectra and shared by all PFTs;
each PFT gets its own stepwise GLM (Xi et al. 2020) and, optionally, a
random forest on the same scores for comparison.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr
from sklearn.ensemble import RandomForestRegressor

from .eof import EOF, StepwiseGLM, loading_similarity
from .validation import metrics, splits


def build_table(rrs: xr.DataArray, teacher: xr.Dataset | None, pfts: list[str],
                mask: xr.DataArray | None = None) -> tuple[pd.DataFrame, list[str]]:
    """One row per pixel-month with a complete spectrum.

    Returns the table and the Rrs column names. Target columns are
    y_<PFT> = log10(teacher PFT), NaN where the teacher is missing or <= 0.
    """
    spec = rrs.to_dataset(dim="band")
    spec = spec.rename({b: f"Rrs_{int(b)}" for b in rrs["band"].values})
    rcols = list(spec.data_vars)
    if teacher is not None:
        spec = xr.merge([spec, teacher[pfts]], join="left")
    if mask is not None:
        spec = spec.where(mask)
    df = spec.to_dataframe().reset_index()
    df = df.dropna(subset=rcols).reset_index(drop=True)
    if teacher is not None:
        for p in pfts:
            v = df.pop(p)
            df[f"y_{p}"] = np.log10(v.where(v > 0))
    return df, rcols


class EOFPFT:
    """EOF basis + one regression per PFT."""

    def __init__(self, pfts: list[str], ecfg: dict, mcfg: dict | None = None, kind: str = "glm"):
        self.pfts, self.ecfg, self.kind = pfts, ecfg, kind
        self.mcfg = mcfg or {}
        self.eof = EOF(ecfg.get("min_singular_ratio", 1e-4))
        self.models: dict[str, object] = {}

    def features(self, X: np.ndarray) -> np.ndarray:
        F = self.eof.transform(X)
        if self.ecfg.get("add_magnitude", False):
            F = np.column_stack([F, np.log10(np.clip(X.mean(axis=1), 1e-6, None))])
        return F

    def fit(self, df: pd.DataFrame, rcols: list[str]) -> "EOFPFT":
        X = df[rcols].to_numpy()
        self.eof.fit(X)
        F = self.features(X)
        for p in self.pfts:
            y = df[f"y_{p}"].to_numpy()
            ok = np.isfinite(y) & np.isfinite(F).all(axis=1)
            if self.kind == "glm":
                self.models[p] = StepwiseGLM().fit(F[ok], y[ok])
            else:
                rf = self.ecfg.get("rf", {})
                self.models[p] = RandomForestRegressor(
                    n_estimators=rf.get("n_estimators", 50),
                    min_samples_leaf=rf.get("min_samples_leaf", 5),
                    max_samples=rf.get("max_samples"),
                    random_state=self.mcfg.get("random_state", 42),
                    n_jobs=self.mcfg.get("n_jobs", -1),
                ).fit(F[ok], y[ok])
        return self

    def predict(self, df: pd.DataFrame, rcols: list[str]) -> pd.DataFrame:
        F = self.features(df[rcols].to_numpy())
        ok = np.isfinite(F).all(axis=1)
        out = pd.DataFrame(index=df.index)
        for p, m in self.models.items():
            pred = np.full(len(df), np.nan)
            pred[ok] = m.predict(F[ok])
            out[f"yhat_{p}"] = pred
        return out


def _score(df: pd.DataFrame, pred: pd.DataFrame, pfts: list[str]) -> list[dict]:
    rows = []
    for p in pfts:
        y, yh = df[f"y_{p}"].to_numpy(), pred[f"yhat_{p}"].to_numpy()
        ok = np.isfinite(y) & np.isfinite(yh)
        if ok.sum() > 2:
            rows.append({"pft": p, **metrics(y[ok], yh[ok])})
    return rows


def kinds(ecfg: dict) -> list[str]:
    return ["glm", "rf"] if ecfg.get("compare_rf", True) else ["glm"]


def cross_validate(df, rcols, pfts, ecfg, mcfg, vcfg, scheme) -> pd.DataFrame:
    """EOF and regressions are refitted inside each fold (no leakage of test spectra)."""
    rows = []
    for fold, (tr, te) in enumerate(splits(df, scheme, vcfg, mcfg.get("random_state", 42))):
        for kind in kinds(ecfg):
            m = EOFPFT(pfts, ecfg, mcfg, kind).fit(df.iloc[tr], rcols)
            test = df.iloc[te]
            for r in _score(test, m.predict(test, rcols), pfts):
                rows.append({"scheme": scheme, "fold": fold, "model": kind, **r})
    return pd.DataFrame(rows)


def learning_curve(df, rcols, pfts, ecfg, mcfg, vcfg) -> pd.DataFrame:
    """Test skill vs training size on one random split: does the model converge?"""
    rng = np.random.default_rng(mcfg.get("random_state", 42))
    tr, te = next(splits(df, "random_70_30", vcfg, mcfg.get("random_state", 42)))
    test = df.iloc[te]
    rows = []
    for frac in ecfg.get("learning_curve_fractions", [0.1, 0.5, 1.0]):
        n = max(int(frac * len(tr)), 30)
        for rep in range(ecfg.get("learning_curve_repeats", 3) if frac < 1 else 1):
            sub = df.iloc[rng.choice(tr, size=min(n, len(tr)), replace=False)]
            for kind in kinds(ecfg):
                m = EOFPFT(pfts, ecfg, mcfg, kind).fit(sub, rcols)
                for r in _score(test, m.predict(test, rcols), pfts):
                    rows.append({"fraction": frac, "n_train": len(sub), "repeat": rep, "model": kind, **r})
    return pd.DataFrame(rows)


def eof_stability(df, rcols, ecfg, seed: int = 42, k: int = 4) -> pd.DataFrame:
    """Bootstrap the EOF basis; |cosine| of the first k loadings against the full fit."""
    X = df[rcols].to_numpy()
    ref = EOF(ecfg.get("min_singular_ratio", 1e-4)).fit(X)
    rng = np.random.default_rng(seed)
    rows = []
    for b in range(ecfg.get("n_bootstrap_eof", 20)):
        e = EOF(ecfg.get("min_singular_ratio", 1e-4)).fit(X[rng.integers(0, len(X), len(X))])
        for i, c in enumerate(loading_similarity(ref.V, e.V, k)):
            rows.append({"bootstrap": b, "mode": i + 1, "abs_cosine": c})
    return pd.DataFrame(rows)


def eof_summary(model: EOFPFT, rcols: list[str]) -> pd.DataFrame:
    ev = model.eof.explained_variance()
    load = pd.DataFrame(model.eof.V, index=rcols, columns=[f"EOF{i + 1}" for i in range(ev.size)]).T
    load.insert(0, "explained_variance", ev)
    return load


def glm_terms(model: EOFPFT) -> pd.DataFrame:
    rows = []
    for p, m in model.models.items():
        if isinstance(m, StepwiseGLM):
            rows.append({"pft": p, "selected_modes": " ".join(f"EOF{j + 1}" for j in m.selected),
                         "n_terms": len(m.selected), "aic": m.aic,
                         "coef": " ".join(f"{c:.4g}" for c in m.coef)})
    return pd.DataFrame(rows)


def transfer(model: EOFPFT, df_test: pd.DataFrame, rcols, pfts) -> pd.DataFrame:
    """Skill on an independent period, overall and per month."""
    pred = model.predict(df_test, rcols)
    rows = [{"month": "all", **r} for r in _score(df_test, pred, pfts)]
    for t, idx in df_test.groupby("time").groups.items():
        rows += [{"month": pd.Timestamp(t).strftime("%Y-%m"), **r}
                 for r in _score(df_test.loc[idx], pred.loc[idx], pfts)]
    return pd.DataFrame(rows)
