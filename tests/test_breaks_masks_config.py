"""Difference break tests, coast distance / domains, config.local.yaml merge and glm/rf extra features."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr
import yaml

from goc_pft.config import deep_merge, load_config
from goc_pft.homogeneity import difference_breaks, effective_n, forced_break, lag1_autocorr, pettitt
from goc_pft.masks import coast_distance_km, domain_masks, land_from_product
from goc_pft.pilot import EOFPFT, glm_terms

MONTHS = pd.date_range("2014-05-01", "2021-12-01", freq="MS")


def ar1(n, phi, sd, rng):
    e = rng.normal(0, sd, n)
    x = np.empty(n)
    x[0] = e[0]
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    return x


# ---------- difference break tests ----------

def test_difference_removes_shared_change_and_keeps_product_step():
    rng = np.random.default_rng(0)
    season = 0.3 * np.sin(2 * np.pi * MONTHS.month.to_numpy() / 12)
    shared = np.where(MONTHS >= "2016-05-01", 0.10, 0.0)          # real change seen by both
    product = np.where(MONTHS >= "2018-02-01", 0.15, 0.0)         # artifact of the reference only
    model = pd.Series(-1.5 + season + shared + ar1(len(MONTHS), 0.3, 0.02, rng), MONTHS)
    ref = model + product + rng.normal(0, 0.01, len(MONTHS))
    t = difference_breaks(ref, model, ["2016-05", "2018-05"], 24)
    f = t[(t["test"] == "forced") & ~t["deseasonalized"]]
    f = f.set_index(f["date"].astype(str).str[:7])
    assert abs(f.loc["2016-05", "step"]) < 0.03 and f.loc["2016-05", "p_adj"] > 0.05
    assert f.loc["2018-05", "step"] > 0.1 and f.loc["2018-05", "p_adj"] < 0.05
    pt = t[(t["test"] == "pettitt") & t["deseasonalized"]].iloc[0]
    assert abs((pd.Timestamp(pt["date"]) - pd.Timestamp("2018-02-01")).days) <= 62
    assert set(t["deseasonalized"]) == {False, True}


def test_autocorrelation_adjustment_is_conservative():
    rng = np.random.default_rng(1)
    s = pd.Series(ar1(len(MONTHS), 0.8, 0.05, rng), MONTHS)
    fb = forced_break(s, "2018-05", 24)
    assert fb["r1"] > 0.3
    assert fb["n_eff_before"] < fb["n_before"]
    assert fb["p_adj"] >= fb["p"]
    pt = pettitt(s)
    assert pt["p_adj"] >= pt["p"]
    assert effective_n(48, 0.0) == 48
    assert effective_n(48, 0.5) == pytest.approx(16.0)
    assert effective_n(48, -0.4) == 48          # negative r1 is not used to inflate n
    assert abs(lag1_autocorr(np.tile([1.0, -1.0], 20)) + 1) < 0.1


@pytest.mark.skipif(
    not Path("C:/datos/goc-pft/results/eof_modisa_2012-05_2015-04/compare_regional_series.csv").exists(),
    reason="Track A results not on this machine")
def test_regression_diff_steps_modis_box():
    """GlobColour - dnn on the whole box (MODIS-Aqua run of 2026-12-09), raw difference."""
    f = Path("C:/datos/goc-pft/results/eof_modisa_2012-05_2015-04/compare_regional_series.csv")
    s = pd.read_csv(f, header=[0, 1], index_col=0, skiprows=[2])
    s.index = pd.to_datetime(s.index)

    def steps(p):
        t = difference_breaks(s[(p, "globcolour")], s[(p, "dnn")], ["2016-05", "2018-05"], 24)
        t = t[~t["deseasonalized"]]
        f = t[t["test"] == "forced"]
        f = f.set_index(f["date"].astype(str).str[:7])
        return f, pd.Timestamp(t[t["test"] == "pettitt"]["date"].iloc[0])

    f, pt = steps("DIATO")
    assert f.loc["2016-05", "step"] == pytest.approx(0.019, abs=0.003) and f.loc["2016-05", "p"] > 0.05
    assert f.loc["2018-05", "step"] == pytest.approx(0.160, abs=0.003) and f.loc["2018-05", "p"] < 0.05
    assert pt.strftime("%Y-%m") == "2018-02"
    f, _ = steps("MICRO")
    assert f.loc["2018-05", "step"] == pytest.approx(0.136, abs=0.003)
    f, _ = steps("GREEN")
    assert f.loc["2016-05", "step"] == pytest.approx(0.009, abs=0.003) and f.loc["2016-05", "p"] > 0.05
    assert f.loc["2018-05", "step"] == pytest.approx(0.041, abs=0.003)


# ---------- land, coast distance and domains ----------

def grid(nlat=40, nlon=30):
    lat = np.round(20.0 + np.arange(nlat) * (1 / 24), 4)
    lon = np.round(-110.0 + np.arange(nlon) * (1 / 24), 4)
    return lat, lon


def test_land_and_coast_distance():
    lat, lon = grid()
    time = pd.date_range("2015-01-01", periods=3, freq="MS")
    v = np.ones((3, lat.size, lon.size))
    v[:, :, :5] = np.nan                    # land: first 5 columns, NaN in every month
    v[0, 10, 20] = np.nan                   # a cloudy pixel in one month is still water
    ds = xr.Dataset({"DIATO": (("time", "lat", "lon"), v)}, coords={"time": time, "lat": lat, "lon": lon})
    land = land_from_product(ds)
    assert bool(land.isel(lat=0, lon=0)) and not bool(land.isel(lat=10, lon=20))
    d = coast_distance_km(land)
    assert np.isnan(d.isel(lat=3, lon=2))
    dx = (1 / 24) * 111.32 * np.cos(np.deg2rad(lat.mean()))
    # column 5 is the first water column: one pixel from land
    np.testing.assert_allclose(d.isel(lon=5).values, dx, rtol=2e-3)   # grid rounded to 4 decimals
    np.testing.assert_allclose(d.isel(lon=15).values, 11 * dx, rtol=2e-3)


def test_domain_masks_polygon_and_coast_split(tmp_path):
    lat, lon = grid()
    time = pd.date_range("2015-01-01", periods=2, freq="MS")
    v = np.ones((2, lat.size, lon.size))
    v[:, :, :5] = np.nan
    ds = xr.Dataset({"DIATO": (("time", "lat", "lon"), v)}, coords={"time": time, "lat": lat, "lon": lon})
    poly = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": {
        "type": "Polygon", "coordinates": [[[-111, 20.5], [-108, 20.5], [-108, 22], [-111, 22], [-111, 20.5]]]}}]}
    f = tmp_path / "p.geojson"
    f.write_text(json.dumps(poly))
    doms = domain_masks(ds, {"gulf_polygon": f, "coast_km": 25, "coast_km_sensitivity": [10]})
    assert set(doms) >= {"caja_completa", "golfo_total", "golfo_costa", "golfo_oceano",
                         "golfo_costa_10km", "golfo_oceano_10km"}
    g, c, o = doms["golfo_total"], doms["golfo_costa"], doms["golfo_oceano"]
    assert int(g.sum()) == int(c.sum()) + int(o.sum())
    assert not bool((c & o).any())
    assert not bool(g.sel(lat=20.0, method="nearest").any())       # south of the polygon
    assert not bool((g & land_from_product(ds)).any())              # land never in a domain
    assert int(doms["golfo_costa_10km"].sum()) < int(c.sum())


# ---------- config.local.yaml ----------

def test_deep_merge_and_local_config(tmp_path):
    assert deep_merge({"a": {"b": 1, "c": [1, 2]}, "d": 1}, {"a": {"c": [3]}, "e": 2}) == \
        {"a": {"b": 1, "c": [3]}, "d": 1, "e": 2}
    base = {"paths": {"raw": "data/raw", "models": "models"},
            "eof_pft": {"sensors": {"modisa": {"file": "data/raw/m.nc", "bands": [412, 443]}}},
            "region": {"lat_min": 20}}
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(base))
    local = {"paths": {"raw": str(tmp_path / "abs_raw")},
             "eof_pft": {"sensors": {"modisa": {"file": str(tmp_path / "abs.nc")}}}}
    (tmp_path / "config.local.yaml").write_text(yaml.safe_dump(local))
    cfg = load_config(tmp_path / "config.yaml")
    assert cfg["paths"]["raw"] == tmp_path / "abs_raw"
    assert cfg["paths"]["models"].name == "models" and cfg["paths"]["models"].is_absolute()
    assert cfg["eof_pft"]["sensors"]["modisa"]["file"] == tmp_path / "abs.nc"
    assert cfg["eof_pft"]["sensors"]["modisa"]["bands"] == [412, 443]      # kept from config.yaml
    assert load_config(tmp_path / "config.yaml", local=False)["paths"]["raw"].name == "raw"


# ---------- glm / rf with extra features ----------

def test_glm_and_rf_use_sst_when_configured():
    rng = np.random.default_rng(3)
    n, bands = 4000, [412, 443, 490, 555, 670]
    lam = (np.array(bands) - 520) / 130.0
    c = rng.normal(0, 1, n)
    X = 0.004 - 0.0015 * lam + np.outer(c, -0.001 * lam) + rng.normal(0, 1e-5, (n, len(bands)))
    sst = rng.normal(24, 3, n)
    rcols = [f"Rrs_{b}" for b in bands]
    df = pd.DataFrame(X, columns=rcols).assign(sst=sst, time=pd.Timestamp("2015-01-01"))
    df["y_DIATO"] = 0.1 * c + 0.1 * (sst - 24) + rng.normal(0, 0.02, n)   # mostly SST-driven
    base = {"min_singular_ratio": 1e-4, "rf": {"n_estimators": 20, "min_samples_leaf": 5}}
    r2 = {}
    for extra in ([], ["sst"]):
        for kind in ("glm", "rf"):
            train, test = df.iloc[:3000], df.iloc[3000:]           # out-of-sample skill
            m = EOFPFT(["DIATO"], {**base, "extra_features": extra}, {"n_jobs": 1}, kind).fit(train, rcols)
            yh = m.predict(test, rcols)["yhat_DIATO"]
            r2[(kind, bool(extra))] = 1 - np.var(test["y_DIATO"] - yh) / np.var(test["y_DIATO"])
            if kind == "glm" and extra:
                assert "sst" in glm_terms(m)["selected_modes"].iloc[0]
    assert r2[("glm", False)] < 0.3 and r2[("glm", True)] > 0.85
    assert r2[("rf", False)] < 0.3 and r2[("rf", True)] > 0.85
    m = EOFPFT(["DIATO"], {**base, "extra_features": ["sst"]}, {"n_jobs": 1}, "glm").fit(df, rcols)
    with pytest.raises(KeyError):
        m.predict(df.drop(columns="sst"), rcols)
