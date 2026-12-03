"""Pixel tables for training and prediction."""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr


def scale_coord(x, vmin: float, vmax: float):
    """Linear scaling to [-1, 1], as in Xi et al. (2025)."""
    return 2.0 * (np.asarray(x, dtype=float) - vmin) / (vmax - vmin) - 1.0


def coord_bounds(cfg: dict) -> tuple[tuple[float, float], tuple[float, float]]:
    if cfg["model"].get("coord_scaling", "region") == "global":
        return (-90.0, 90.0), (-180.0, 180.0)
    r = cfg["region"]
    return (r["lat_min"], r["lat_max"]), (r["lon_min"], r["lon_max"])


def build_table(olci: xr.DataArray, target: xr.DataArray | None, cfg: dict,
                mask: xr.DataArray | None = None) -> pd.DataFrame:
    """Flatten (time, lat, lon) fields into one row per valid pixel-month.

    Columns: time, lat, lon, month, x_lat, x_lon, month_sin, month_cos,
    log_olci and, when `target` is given, y = log10(target).
    Pixels with non-positive or missing values are dropped.
    """
    fields = {"olci": olci}
    if target is not None:
        olci, target = xr.align(olci, target, join="inner")
        fields = {"olci": olci, "target": target}
    ds = xr.Dataset(fields)
    if mask is not None:
        ds = ds.where(mask)
    df = ds.to_dataframe()[list(fields)].reset_index()

    valid = df["olci"] > 0
    if target is not None:
        valid &= df["target"] > 0
    df = df.loc[valid].reset_index(drop=True)

    (lat0, lat1), (lon0, lon1) = coord_bounds(cfg)
    df["x_lat"] = scale_coord(df["lat"], lat0, lat1)
    df["x_lon"] = scale_coord(df["lon"], lon0, lon1)
    df["log_olci"] = np.log10(df["olci"])
    df["month"] = pd.to_datetime(df["time"]).dt.month
    df["month_sin"] = np.sin(2 * np.pi * df["month"] / 12)
    df["month_cos"] = np.cos(2 * np.pi * df["month"] / 12)
    if target is not None:
        df["y"] = np.log10(df["target"])
    return df
