"""Random-forest correction, one model per PFT."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xarray as xr
from sklearn.ensemble import RandomForestRegressor

from .features import build_table


def make_model(mcfg: dict) -> RandomForestRegressor:
    return RandomForestRegressor(
        n_estimators=mcfg.get("n_estimators", 30),
        max_depth=mcfg.get("max_depth"),
        min_samples_leaf=mcfg.get("min_samples_leaf", 1),
        random_state=mcfg.get("random_state", 42),
        n_jobs=mcfg.get("n_jobs", -1),
    )


def fit(df: pd.DataFrame, mcfg: dict) -> RandomForestRegressor:
    model = make_model(mcfg)
    model.fit(df[mcfg["features"]].to_numpy(), df["y"].to_numpy())
    return model


def correct_field(model: RandomForestRegressor, olci: xr.DataArray, cfg: dict,
                  mask: xr.DataArray | None = None) -> xr.DataArray:
    """Apply a trained model to an OLCI PFT field; returns merged-consistent values (mg m-3)."""
    df = build_table(olci, None, cfg, mask)
    pred = model.predict(df[cfg["model"]["features"]].to_numpy())
    out = (
        pd.Series(np.power(10.0, pred), index=pd.MultiIndex.from_frame(df[["time", "lat", "lon"]]))
        .to_xarray()
        .reindex_like(olci)
    )
    out.name = olci.name
    out.attrs = dict(olci.attrs)
    out.attrs["comment"] = "OLCI PFT harmonized to the merged-sensor record (random forest, Xi et al. 2025 approach)"
    return out


def model_path(models_dir: str | Path, pft: str) -> Path:
    return Path(models_dir) / f"rf_{pft}.joblib"


def save(model: RandomForestRegressor, models_dir: str | Path, pft: str) -> Path:
    path = model_path(models_dir, pft)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)
    return path


def load(models_dir: str | Path, pft: str) -> RandomForestRegressor:
    return joblib.load(model_path(models_dir, pft))
