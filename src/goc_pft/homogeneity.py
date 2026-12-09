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


def lag1_autocorr(resid: np.ndarray) -> float:
    """Lag-1 autocorrelation of a residual series (sum r_t r_t+1 / sum r_t^2), NaN if undefined."""
    r = np.asarray(resid, dtype=float)
    r = r[np.isfinite(r)]
    if r.size < 3 or not np.any(r):
        return np.nan
    r = r - r.mean()
    return float(np.sum(r[:-1] * r[1:]) / np.sum(r * r))


def effective_n(n: int, r1: float) -> float:
    """n_eff = n (1 - r1) / (1 + r1) for an AR(1)-like series; r1 clipped to [0, 0.95]."""
    r = 0.0 if not np.isfinite(r1) else float(np.clip(r1, 0.0, 0.95))
    return n * (1.0 - r) / (1.0 + r)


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
    # Autocorrelation: Var(U) grows by n / n_eff, so K^2 is deflated by n_eff / n.
    resid = np.concatenate([x[: tau + 1] - x[: tau + 1].mean(), x[tau + 1:] - x[tau + 1:].mean()])
    r1 = lag1_autocorr(resid)
    n_eff = effective_n(n, r1)
    p_adj = min(1.0, 2.0 * np.exp(-6.0 * k**2 * (n_eff / n) / (n**3 + n**2)))
    return {
        "n": n,
        "K": k,
        "change_time": v.index[tau + 1],
        "p": p,
        "mean_before": float(x[: tau + 1].mean()),
        "mean_after": float(x[tau + 1:].mean()),
        "step": float(x[tau + 1:].mean() - x[: tau + 1].mean()),
        "r1": r1,
        "n_eff": n_eff,
        "p_adj": p_adj,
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
        return {"date": d, "n_before": len(before), "n_after": len(after), "step": np.nan, "t": np.nan, "p": np.nan,
                "r1": np.nan, "n_eff_before": np.nan, "n_eff_after": np.nan, "se_adj": np.nan, "p_adj": np.nan}
    t, p = stats.ttest_ind(after, before, equal_var=False)
    # Same Welch test with effective sample sizes from the lag-1 autocorrelation of the
    # residuals around the two segment means (pooled, in time order).
    resid = np.concatenate([before - before.mean(), after - after.mean()])
    r1 = lag1_autocorr(resid)
    nb, na = effective_n(len(before), r1), effective_n(len(after), r1)
    vb, va = before.var(ddof=1) / max(nb, 2.0), after.var(ddof=1) / max(na, 2.0)
    se = float(np.sqrt(vb + va))
    step = float(after.mean() - before.mean())
    if se > 0:
        dof = (vb + va) ** 2 / (vb**2 / max(nb - 1, 1.0) + va**2 / max(na - 1, 1.0))
        p_adj = float(2 * stats.t.sf(abs(step / se), dof))
    else:
        p_adj = 0.0 if step != 0 else 1.0
    return {
        "date": d,
        "n_before": len(before),
        "n_after": len(after),
        "step": step,
        "t": float(t),
        "p": float(p),
        "r1": r1,
        "n_eff_before": nb,
        "n_eff_after": na,
        "se_adj": se,
        "p_adj": p_adj,
    }


def difference_breaks(reference: pd.Series, model: pd.Series, dates: list[str],
                      window_months: int = 24) -> pd.DataFrame:
    """Break tests on the difference reference - model (e.g. GlobColour - single-sensor model).

    Natural variability common to both series cancels in the difference, so a step left in
    it is a change of one product relative to the other. Run on the raw and on the
    deseasonalized difference: forced breaks at each date (window on each side) and Pettitt.
    """
    diff = (reference - model).dropna()
    rows = []
    for deseas, x in ((False, diff), (True, deseasonalize(diff))):
        for d in dates:
            rows.append({"test": "forced", "deseasonalized": deseas, **forced_break(x, d, window_months)})
        pt = pettitt(x)
        rows.append({"test": "pettitt", "deseasonalized": deseas, "date": pt["change_time"],
                     "n_before": None, "n_after": None, "step": pt.get("step", np.nan), "t": np.nan,
                     "p": pt["p"], "r1": pt.get("r1", np.nan), "n_eff_before": pt.get("n_eff", np.nan),
                     "n_eff_after": np.nan, "se_adj": np.nan, "p_adj": pt.get("p_adj", np.nan)})
    return pd.DataFrame(rows)
