"""Synthetic tests for the DNN covariates (SST gap filling, Gulf/Pacific flag, extra inputs)."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from goc_pft.covariates import fill_gaps, gulf_flag
from goc_pft.dnn import DNNPFT


def test_gulf_flag_splits_at_mouth():
    # A "peninsula" (land column) separates a western sea from an eastern gulf that
    # opens to the south; the mouth line closes the gulf.
    lat = np.arange(20.0, 26.0, 0.25)
    lon = np.arange(-112.0, -104.0, 0.25)
    lon2d, lat2d = np.meshgrid(lon, lat)
    land = (np.abs(lon2d + 109.0) < 0.3) & (lat2d > 21.9)
    water = xr.DataArray(~land, coords={"lat": lat, "lon": lon}, dims=("lat", "lon"))
    mouth = [[-109.0, 21.9], [-104.0, 21.9]]  # spans the gulf to the east edge
    f = gulf_flag(water, mouth=mouth, seed=[-107.0, 24.0])
    assert f.sel(lat=24.0, lon=-107.0) == 1          # inside the gulf
    assert f.sel(lat=24.0, lon=-111.0) == 0          # west of the peninsula
    assert f.sel(lat=20.5, lon=-107.0) == 0          # south of the mouth
    assert np.isnan(f.sel(lat=24.0, lon=-109.0))     # land
    with pytest.raises(ValueError):
        gulf_flag(water, mouth=mouth, seed=[-109.0, 24.0])


def test_fill_gaps_keeps_valid_and_fills_holes():
    a = np.arange(36, dtype=float).reshape(1, 6, 6)
    a[0, 2:4, 2:4] = np.nan
    a[0, 0, 0] = np.nan
    da = xr.DataArray(a, dims=("time", "lat", "lon"))
    f = fill_gaps(da).values
    assert np.isfinite(f).all()
    ok = np.isfinite(a)
    assert np.allclose(f[ok], a[ok])
    assert a[0][ok[0]].min() <= f[0, 2, 2] <= a[0][ok[0]].max()


def test_dnn_uses_extra_inputs():
    rng = np.random.default_rng(0)
    n = 3000
    bands = [f"Rrs_{b}" for b in (412, 443, 488, 555, 667)]
    df = pd.DataFrame(rng.uniform(1e-3, 1e-2, (n, len(bands))), columns=bands)
    df["time"] = pd.Timestamp("2013-01-01") + pd.to_timedelta(rng.integers(0, 365, n), "D")
    df["lat"], df["lon"] = rng.uniform(20, 32, n), rng.uniform(-115, -105, n)
    df["sst"], df["gulf"] = rng.uniform(15, 30, n), rng.integers(0, 2, n).astype(float)
    # target driven only by the covariates: the spectrum alone cannot predict it
    df["y_PROKAR"] = 0.05 * (df["sst"] - 22) + 0.4 * df["gulf"] + rng.normal(0, 0.02, n)
    base = {"dnn": {"width": 32, "n_blocks": 1, "max_epochs": 40, "patience": 5, "members": 1, "device": "cpu",
                    "use_month": False}, "_region": {"lat_min": 20, "lat_max": 32, "lon_min": -115.5, "lon_max": -104.5}}
    with_cov = {**base, "dnn": {**base["dnn"], "use_sst": True, "use_gulf": True}}
    r2 = {}
    for name, c in (("base", base), ("cov", with_cov)):
        m = DNNPFT(["PROKAR"], c, {"random_state": 1}).fit(df, bands)
        yh = m.predict(df, bands)["yhat_PROKAR"]
        r2[name] = 1 - np.mean((df["y_PROKAR"] - yh) ** 2) / np.var(df["y_PROKAR"])
    assert r2["cov"] > 0.9 > r2["base"]
    with pytest.raises(KeyError):
        DNNPFT(["PROKAR"], with_cov, {}).fit(df.drop(columns="sst"), bands)


def test_dnn_calibration_widens_overconfident_sd():
    # The last months are noisier than the first ones: a network trained on all months
    # under-covers them, and the factor learned on the held-out block must be > 1.
    rng = np.random.default_rng(1)
    n_per, months = 400, pd.date_range("2013-01-01", periods=24, freq="MS")
    rows = []
    for k, t in enumerate(months):
        x = rng.uniform(1e-3, 1e-2, (n_per, 5))
        noise = 0.02 if k < 12 else 0.10
        y = 30 * x[:, 1] - 20 * x[:, 3] + rng.normal(0, noise, n_per)
        rows.append(pd.DataFrame(x, columns=[f"Rrs_{b}" for b in (412, 443, 488, 555, 667)]).assign(time=t, y_P=y))
    df = pd.concat(rows, ignore_index=True)
    bands = [f"Rrs_{b}" for b in (412, 443, 488, 555, 667)]
    cfg = {"dnn": {"width": 32, "n_blocks": 1, "max_epochs": 30, "patience": 5, "members": 1, "device": "cpu",
                   "use_month": False, "calibration": {"enabled": True, "holdout_months": 6, "quantile": 0.95}}}
    m = DNNPFT(["P"], cfg, {"random_state": 0}).fit(df, bands)
    assert m.calibration is not None and len(m.calibration) == 1
    assert m.sd_scale[0] > 1.0
    raw = DNNPFT(["P"], cfg, {"random_state": 0}, calibrate=False)
    raw.nets, raw.x_mu, raw.x_sd, raw.y_mu, raw.y_sd = m.nets, m.x_mu, m.x_sd, m.y_mu, m.y_sd
    a, b = m.predict(df, bands), raw.predict(df, bands)
    assert np.allclose(a["sd_P"], m.sd_scale[0] * b["sd_P"])
    assert np.allclose(a["yhat_P"], b["yhat_P"])
