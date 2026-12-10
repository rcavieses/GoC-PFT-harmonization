"""Metrics of the GlobColour PFT manuscript (ocean_primary_production repo), reimplemented so the
single-sensor series can be compared number for number.

Sources in that repository: analysis/complementarios/comun.py (forced_step, pct_change),
manuscript/reanalysis/escalon.py (Pettitt + step model), stl_recortado.py (seasonal amplitude) and
serie_cuenca.py (biomass-weighted composition of the 5-group partition).

Manuscript conventions: the regional series is the spatial mean of the monthly field in linear
units (mg m-3) over the valid pixels of the polygon; steps are fitted to log10 of that series.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

G5 = ["DIATO", "DINO", "GREEN", "HAPTO", "PROKAR"]
NW_LAGS = 12


def deseason(y: pd.Series) -> pd.Series:
    return y - y.groupby(y.index.month).transform("mean")


def pettitt(x) -> tuple[int, int, float]:
    x = np.asarray(x, float)
    n = len(x)
    U = np.array([np.sign(x[:t, None] - x[None, t:]).sum() for t in range(1, n)])
    k = int(np.argmax(np.abs(U)))
    K = abs(U[k])
    p = 2 * np.exp(-6 * K ** 2 / (n ** 3 + n ** 2))
    return k + 1, int(K), float(min(p, 1.0))


def _ssr(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ b
    return float(r @ r), b


def _month_dummies(idx: pd.DatetimeIndex) -> np.ndarray:
    return pd.get_dummies(idx.month).values.astype(float)


def step_search(y: pd.Series, n_perm: int = 500, seed: int = 0):
    """y ~ month effects + step(t >= tau), tau in 20-80 % of the record; p by 12-month block permutation."""
    y = y.dropna()
    n, v = len(y), y.values
    M = _month_dummies(y.index)
    ssr0, _ = _ssr(M, v)
    best = None
    for tau in range(int(.2 * n), int(.8 * n)):
        s, b = _ssr(np.hstack([M, (np.arange(n) >= tau).astype(float)[:, None]]), v)
        if best is None or s < best[0]:
            best = (s, tau, b[-1])
    s1, tau, delta = best
    F = (ssr0 - s1) / (s1 / (n - 13))
    rng = np.random.default_rng(seed)
    blocks = [v[i:i + 12] for i in range(0, n, 12)]
    Fs = []
    for _ in range(n_perm):
        vp = np.concatenate([blocks[i] for i in rng.permutation(len(blocks))])[:n]
        s0p, _ = _ssr(M, vp)
        sb = min(_ssr(np.hstack([M, (np.arange(n) >= t).astype(float)[:, None]]), vp)[0]
                 for t in range(int(.2 * n), int(.8 * n), 3))
        Fs.append((s0p - sb) / (sb / (n - 13)))
    p = (np.sum(np.array(Fs) >= F) + 1) / (len(Fs) + 1)
    return y.index[tau], float(delta), float(F), float(p)


def change_points(s_log: pd.Series, n_perm: int = 500) -> dict:
    """Pettitt on the deseasonalized log10 series + step model (manuscript Section 3.3e)."""
    s_log = s_log.dropna()
    k, K, p = pettitt(deseason(s_log).values)
    tau, delta, F, pp = step_search(s_log, n_perm=n_perm)
    return {"pettitt_date": f"{s_log.index[k]:%Y-%m}", "pettitt_p": p, "step_date": f"{tau:%Y-%m}",
            "step_log10": delta, "step_factor": 10 ** delta, "step_p_perm": pp}


def forced_step(y: pd.Series, date: str) -> dict:
    """y ~ month effects + step(t >= date) over the whole record, Newey-West (12 lags) CI and p."""
    import statsmodels.api as sm

    y = y.dropna()
    M = _month_dummies(y.index)
    D = (y.index >= pd.Timestamp(date)).astype(float)[:, None]
    fit = sm.OLS(y.values, np.hstack([M, D])).fit(cov_type="HAC", cov_kwds={"maxlags": NW_LAGS})
    d, se = fit.params[-1], fit.bse[-1]
    return {"date": date, "step_log10": float(d), "ci_lo": float(d - 1.96 * se), "ci_hi": float(d + 1.96 * se),
            "factor": float(10 ** d), "p_nw": float(fit.pvalues[-1]), "n": len(y)}


def pct_change(s: pd.Series, a=("2005", "2009"), b=("2015", "2019")) -> float:
    """Change (%) of the mean between two periods, on the linear series."""
    return float(100 * (s[b[0]:b[1]].mean() / s[a[0]:a[1]].mean() - 1))


def pct_change_balanced(s: pd.Series, a=("2005", "2009"), b=("2015", "2019"), keep=None) -> tuple[float, int]:
    """% change between periods using only the months in `keep` (e.g. not flagged for extrapolation),
    seasonally balanced: mean of the calendar-month means, over the calendar months present in both
    periods. Returns (% change, number of calendar months used)."""
    x = s if keep is None else s.reindex(pd.DatetimeIndex(keep)).dropna()
    ca = x[a[0]:a[1]].groupby(x[a[0]:a[1]].index.month).mean()
    cb = x[b[0]:b[1]].groupby(x[b[0]:b[1]].index.month).mean()
    common = ca.index.intersection(cb.index)
    if len(common) == 0:
        return float("nan"), 0
    return float(100 * (cb[common].mean() / ca[common].mean() - 1)), len(common)


def seasonal_amplitude(s: pd.Series, split: str = "2012") -> dict:
    """Robust STL (period 12) on the linear series trimmed to valid months; amplitude = range of the
    mean seasonal cycle before `split` and from `split` on (stl_recortado.py)."""
    from statsmodels.tsa.seasonal import STL

    s = s.asfreq("MS")
    core = s[s.first_valid_index():s.last_valid_index()].interpolate(method="time")
    seas = STL(core, period=12, robust=True).fit().seasonal
    before = seas[:str(int(split) - 1)]
    after = seas[split:]
    a0 = float(np.ptp(before.groupby(before.index.month).mean()))
    a1 = float(np.ptp(after.groupby(after.index.month).mean()))
    return {"amp_before": a0, "amp_after": a1, "amp_change_pct": 100 * (a1 / a0 - 1)}


def composition(D: pd.DataFrame, periods: dict[str, tuple[str, str]]) -> pd.DataFrame:
    """Biomass-weighted composition of the 5 groups: 100 * mean(group) / sum of the means."""
    rows = {}
    for k, (a, b) in periods.items():
        m = D.loc[a:b, G5].mean()
        rows[k] = 100 * m / m.sum()
    return pd.DataFrame(rows).T
