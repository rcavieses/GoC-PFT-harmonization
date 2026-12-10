"""Linear trends of the regional series (GlobColour and single-sensor models) over a period.

Reads <results>/<domain>/compare_regional_series.csv (regional means of log10 over the pixel-months
valid in every series), deseasonalizes each series (monthly climatology of the period), fits OLS
against time with Newey-West (HAC, 12 lags) errors - the manuscript's trend method - and reports
the slope as % per decade, 10^(10*b) - 1, with its 95 % CI. Also the trend of GlobColour - model.

Usage:
    python scripts/trackA_trends.py <results_dir> [--domain golfo_total] [--period 2014-05 2021-12]
           [--models dnn glm_sst] [--out trends.csv]
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm


def nw_trend(y: pd.Series, lags: int = 12) -> dict:
    y = y.dropna()
    t = (y.index.year - y.index.year[0]) + (y.index.month - y.index.month[0]) / 12.0
    f = sm.OLS(y.values, sm.add_constant(np.asarray(t, float))).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    b, se = f.params[1], f.bse[1]
    pct = lambda x: 100 * (10 ** (10 * x) - 1)  # noqa: E731
    return {"slope_log10_yr": b, "pct_decade": pct(b), "ci_lo": pct(b - 1.96 * se), "ci_hi": pct(b + 1.96 * se),
            "p_nw": f.pvalues[1], "n": len(y)}


def deseason(s: pd.Series) -> pd.Series:
    return s - s.groupby(s.index.month).transform("mean")


def trends(results: Path, domain: str, period, models) -> pd.DataFrame:
    S = pd.read_csv(results / domain / "compare_regional_series.csv", header=[0, 1], index_col=0)
    S.index = pd.to_datetime(S.index)
    S = S.loc[period[0]:period[1]]
    rows = []
    for p in S.columns.get_level_values(0).unique():
        if p == "NANO":            # identical to HAPTO
            continue
        for k in ["globcolour", *models]:
            if (p, k) not in S:
                continue
            rows.append({"pft": p, "series": k, **nw_trend(deseason(S[(p, k)]))})
        for k in models:
            if (p, k) in S:
                rows.append({"pft": p, "series": f"globcolour-{k}",
                             **nw_trend(deseason(S[(p, "globcolour")] - S[(p, k)]))})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results", type=Path)
    ap.add_argument("--domain", default="golfo_total")
    ap.add_argument("--period", nargs=2, default=["2014-05", "2021-12"])
    ap.add_argument("--models", nargs="+", default=["dnn", "glm_sst"])
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    T = trends(a.results, a.domain, a.period, a.models)
    out = a.out or a.results / a.domain / f"trends_{a.period[0]}_{a.period[1]}.csv"
    T.to_csv(out, index=False)
    with pd.option_context("display.width", 200):
        print(T.round(3).to_string(index=False))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
