"""Homogeneity tests on regional monthly series."""

from __future__ import annotations

import numpy as np
import pandas as pd
import xarray as xr
from scipy import stats


def regional_series(da: xr.DataArray, mask: xr.DataArray | None = None, log: bool = True) -> pd.Series:
    """Area-weighted (cos lat) spatial mean per month; in log10 space by default."""
    x = np.log10(da.where(da > 0)) if log else da
    if mask is not None:
        x = x.where(mask)
    weights = np.cos(np.deg2rad(x["lat"]))
    s = x.weighted(weights).mean(("lat", "lon")).to_series()
    s.index = pd.to_datetime(s.index)
    return s


def deseasonalize(s: pd.Series) -> pd.Series:
    """Anomalies with respect to the monthly climatology of the whole series."""
    return s - s.groupby(s.index.month).transform("mean")


def pettitt(s: pd.Series) -> dict:
    """Pettitt (1979) change-point test.

    U_t = sum_{i<=t} sum_{j>t} sgn(x_i - x_j); K = max|U_t|;
    p ~= 2 exp(-6 K^2 / (n^3 + n^2)). `change_time` is the first month
    of the second segment. Serial correlation makes p optimistic.
    """
    v = s.dropna()
    x = v.to_numpy()
    n = x.size
    if n < 3:
        return {"n": n, "K": np.nan, "change_time": pd.NaT, "p": np.nan}
    d = np.sign(x[:, None] - x[None, :]).sum(axis=1)
    u = np.cumsum(d)[:-1]
    tau = int(np.argmax(np.abs(u)))
    k = float(np.abs(u[tau]))
    p = min(1.0, 2.0 * np.exp(-6.0 * k**2 / (n**3 + n**2)))
    return {
        "n": n,
        "K": k,
        "change_time": v.index[tau + 1],
        "p": p,
        "mean_before": float(x[: tau + 1].mean()),
        "mean_after": float(x[tau + 1:].mean()),
    }


def forced_break(s: pd.Series, date: str, window_months: int = 24) -> dict:
    """Welch t-test of the mean before vs after a known date (window on each side).

    Serial correlation inflates significance; treat p as indicative.
    """
    d = pd.Timestamp(date)
    v = s.dropna()
    before = v[(v.index >= d - pd.DateOffset(months=window_months)) & (v.index < d)]
    after = v[(v.index >= d) & (v.index < d + pd.DateOffset(months=window_months))]
    if len(before) < 3 or len(after) < 3:
        return {"date": d, "n_before": len(before), "n_after": len(after), "step": np.nan, "t": np.nan, "p": np.nan}
    t, p = stats.ttest_ind(after, before, equal_var=False)
    return {
        "date": d,
        "n_before": len(before),
        "n_after": len(after),
        "step": float(after.mean() - before.mean()),
        "t": float(t),
        "p": float(p),
    }
