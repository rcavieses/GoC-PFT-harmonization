"""Manuscript metrics (step, % change, STL amplitude, composition) and the manuscript polygon."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from goc_pft import manuscript_metrics as mm

REPO = Path(__file__).resolve().parents[1]


def _monthly(start="2002-07", end="2024-12", seed=0):
    t = pd.date_range(start, end, freq="MS")
    rng = np.random.default_rng(seed)
    season = 0.2 * np.sin(2 * np.pi * (t.month - 1) / 12)
    return t, season, rng


def test_forced_step_recovers_known_step():
    t, season, rng = _monthly()
    y = pd.Series(season + 0.3 * (t >= "2012-11-01") + rng.normal(0, 0.03, len(t)), index=t)
    r = mm.forced_step(y, "2012-11")
    assert r["step_log10"] == pytest.approx(0.3, abs=0.02)
    assert r["ci_lo"] < 0.3 < r["ci_hi"] and r["p_nw"] < 1e-6
    cp = mm.change_points(y, n_perm=20)
    assert cp["step_date"] == "2012-11" and cp["pettitt_date"] in ("2012-10", "2012-11", "2012-12")


def test_pct_change_and_composition():
    t, _, _ = _monthly()
    s = pd.Series(np.where(t < "2012-01-01", 2.0, 1.0), index=t)
    assert mm.pct_change(s) == pytest.approx(-50.0)
    D = pd.DataFrame({"DIATO": 1.0, "DINO": 1.0, "GREEN": 2.0, "HAPTO": 0.0, "PROKAR": 0.0}, index=t)
    D.loc["2017":, "GREEN"] = 6.0
    c = mm.composition(D, {"A": ("2002-07", "2011-12"), "B": ("2017-01", "2024-12")})
    assert c.loc["A", "GREEN"] == pytest.approx(50.0) and c.loc["B", "DIATO"] == pytest.approx(12.5)
    assert np.allclose(c.sum(axis=1), 100)


def test_seasonal_amplitude_halves():
    t, _, rng = _monthly()
    amp = np.where(t < "2012-01-01", 1.0, 0.5)
    s = pd.Series(2 + amp * np.sin(2 * np.pi * (t.month - 1) / 12) + rng.normal(0, 0.01, len(t)), index=t)
    r = mm.seasonal_amplitude(s)
    assert r["amp_change_pct"] == pytest.approx(-50, abs=8)


def test_manuscript_polygon_pixel_count():
    pytest.importorskip("shapely")
    pytest.importorskip("shapefile")
    from goc_pft.masks import shapefile_mask

    shp = REPO / "data" / "masks" / "regionmarinamx.shp"
    if not shp.exists():
        pytest.skip("manuscript shapefile not in data/masks")
    # GlobColour 4 km grid. The product stores its centres in float32 with slightly different
    # rounding than k/24 + 1/48, and one pixel sits on the polygon edge: exact count (13,928, as in
    # the manuscript) on the real grid, +-1 on the analytic one.
    from goc_pft.config import load_config

    try:
        f = load_config()["paths"]["merged_file"]
    except Exception:
        f = None
    if f is not None and Path(f).exists():
        with xr.open_dataset(f) as g:
            la = np.sort(g["latitude" if "latitude" in g.coords else "lat"].values.astype(float))
            lo = g["longitude" if "longitude" in g.coords else "lon"].values.astype(float)
        expected, tol = 13928, 0
    else:
        la = np.arange(20 * 24, 32 * 24) / 24 + 1 / 48
        lo = np.arange(-115.5 * 24, -104.5 * 24) / 24 + 1 / 48
        expected, tol = 13928, 1
    lat = xr.DataArray(la, dims="lat"); lat = lat.assign_coords(lat=lat)
    lon = xr.DataArray(lo, dims="lon"); lon = lon.assign_coords(lon=lon)
    assert abs(int(shapefile_mask(lat, lon, shp).sum()) - expected) <= tol
