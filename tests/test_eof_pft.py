"""Tests for the single-sensor EOF-PFT track on synthetic spectra."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
import yaml

from goc_pft.eof import EOF, StepwiseGLM, loading_similarity, standardize_spectra
from goc_pft.rrs import month_from_filename, stack_monthly

REPO = Path(__file__).resolve().parents[1]
BANDS = [412, 443, 469, 488, 531, 547, 555, 667, 678]
PFTS = ["DIATO", "GREEN"]
REGION = {"lat_min": 20.0, "lat_max": 32.0, "lon_min": -115.5, "lon_max": -104.5}


def spectra_from_latent(c, d, rng):
    """Rrs shape depends on log-chl c and a composition index d."""
    lam = (np.array(BANDS) - 545) / 135.0
    base = 0.004 - 0.0015 * lam
    s_c = -0.0012 * lam            # higher chl -> flatter / greener
    s_d = 0.0004 * np.cos(3 * lam)  # composition signal
    X = base + np.outer(c, s_c) + np.outer(d, s_d)
    return X * (1 + 0.3 * rng.random((len(c), 1))) + rng.normal(0, 2e-5, X.shape)


def latent_fields(time, lat, lon, seed):
    rng = np.random.default_rng(seed)
    shape = (time.size, lat.size, lon.size)
    la = lat[None, :, None]
    c = -0.5 + 0.08 * (la - 26) + 0.3 * np.sin(2 * np.pi * time.month.to_numpy() / 12)[:, None, None] \
        + rng.normal(0, 0.2, shape)
    d = rng.normal(0, 1, shape)
    return c, d, rng


def write_synthetic(tmp_path, years):
    lat = np.round(np.arange(22.0, 29.0, 1 / 4), 4)
    lon = np.round(np.arange(-113.0, -107.0, 1 / 4), 4)
    time = pd.date_range(f"{years[0]}-01-01", f"{years[-1]}-12-01", freq="MS")
    c, d, rng = latent_fields(time, lat, lon, 7)
    X = spectra_from_latent(c.ravel(), d.ravel(), rng).reshape(*c.shape, len(BANDS))
    rrs = xr.DataArray(np.moveaxis(X, -1, 1).astype("float32"),
                       coords={"time": time, "band": BANDS, "lat": lat, "lon": lon},
                       dims=("time", "band", "lat", "lon"))
    rrs[:, :, :2, :2] = np.nan  # land
    rrs.to_dataset(name="Rrs").to_netcdf(tmp_path / "rrs.nc")
    merged = xr.Dataset(coords={"time": time, "latitude": lat, "longitude": lon})
    merged["DIATO"] = (("time", "latitude", "longitude"), 10 ** (c + 0.3 * d - 0.6))
    merged["GREEN"] = (("time", "latitude", "longitude"), 10 ** (0.7 * c - 0.2 * d - 1.2))
    merged.to_netcdf(tmp_path / "merged.nc")


def test_standardize_and_eof_orthonormal():
    rng = np.random.default_rng(0)
    X = spectra_from_latent(rng.normal(size=500), rng.normal(size=500), rng)
    Z, mu = standardize_spectra(X)
    assert np.allclose(Z.mean(axis=1), 0) and np.allclose(Z.std(axis=1), 1)
    e = EOF().fit(X)
    U = e.transform(X)
    assert np.allclose(U.T @ U, np.eye(U.shape[1]), atol=1e-6)
    assert np.isclose(e.explained_variance().sum(), 1)
    assert np.allclose(loading_similarity(e.V, e.V, 3), 1)


def test_stepwise_selects_true_terms():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(2000, 6))
    y = 0.5 + 1.2 * X[:, 1] - 0.8 * X[:, 4] + rng.normal(0, 0.1, 2000)
    m = StepwiseGLM().fit(X, y)
    assert m.selected == [1, 4]
    assert np.allclose(m.coef, [0.5, 1.2, -0.8], atol=0.02)


def test_stack_monthly_nasa_layout(tmp_path):
    lat = np.arange(31.5, 20.0, -0.5)  # NASA L3m: descending latitude
    lon = np.arange(-115.0, -105.0, 0.5)
    files = []
    for month in ["20130101_20130131", "20130201_20130228"]:
        for b in BANDS[:3]:
            f = tmp_path / f"AQUA_MODIS.{month}.L3m.MO.RRS.Rrs_{b}.4km.nc"
            xr.Dataset({f"Rrs_{b}": (("lat", "lon"), np.full((lat.size, lon.size), b * 1e-5))},
                       coords={"lat": lat, "lon": lon}).to_netcdf(f)
            files.append(f)
    assert month_from_filename(files[-1]) == pd.Timestamp("2013-02-01")
    ds = stack_monthly(files, REGION, BANDS[:3])
    assert ds["Rrs"].dims == ("time", "band", "lat", "lon")
    assert list(ds.band.values) == BANDS[:3]
    assert ds.lat.values[0] < ds.lat.values[-1]
    assert np.allclose(ds["Rrs"].sel(band=443), 443e-5)


def test_eof_script_end_to_end(tmp_path):
    write_synthetic(tmp_path, [2013, 2014])
    c = yaml.safe_load((REPO / "config" / "config.yaml").read_text())
    c["pft"]["variables"] = PFTS
    c["model"]["n_jobs"] = 1
    c["paths"].update({"merged_file": str(tmp_path / "merged.nc"), "models": str(tmp_path / "models"),
                       "results": str(tmp_path / "results")})
    c["eof_pft"]["sensors"]["modisa"]["file"] = str(tmp_path / "rrs.nc")
    c["eof_pft"].update({"learning_curve_fractions": [0.05, 1.0], "learning_curve_repeats": 2,
                         "n_bootstrap_eof": 3, "rf": {"n_estimators": 10, "min_samples_leaf": 5, "max_samples": 0.5},
                         "extra_features": []})
    c["eof_pft"]["dnn"].update({"members": 2, "max_epochs": 30, "patience": 5, "width": 32, "n_blocks": 2,
                                "device": "cpu", "use_sst": False, "use_gulf": False,
                                "calibration": {"enabled": True, "holdout_months": 6, "quantile": 0.95}})
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml.safe_dump(c))

    r = subprocess.run([sys.executable, str(REPO / "scripts" / "eof_02_train_validate.py"), "--config", str(cfg_file)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

    out = tmp_path / "results" / "eof_modisa_2013-01_2013-12"
    for f in ["cv_summary.csv", "learning_curve.csv", "eof_stability.csv", "eof_modes.csv",
              "glm_terms.csv", "transfer.csv", "fig_learning_curve.png", "fig_transfer_scatter.png",
              "dnn_calibration.csv"]:
        assert (out / f).exists(), f
    t = pd.read_csv(out / "transfer.csv")
    allt = t[t["month"] == "all"].set_index(["model", "pft"])
    # synthetic relationship is learnable: transfer to 2014 must be skilful for every model
    assert set(allt.index.get_level_values(0)) == {"glm", "rf", "dnn"}
    assert (allt["r2"] > 0.5).all(), allt
    # the network sees brightness that the EOF model discards: it should not be worse
    assert (allt.loc["dnn", "rmsd_log"] <= allt.loc["glm", "rmsd_log"] * 1.05).all(), allt
    # DNN uncertainty is roughly calibrated on the transfer year
    assert allt.loc["dnn", "coverage_95"].between(0.8, 1.0).all(), allt
    assert (out / "dnn_training_history.csv").exists()

    r = subprocess.run([sys.executable, str(REPO / "scripts" / "eof_03_predict_compare.py"), "--config", str(cfg_file),
                        "--period", "2013-01", "2014-12"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    nc = xr.open_dataset(out / "predict_modisa_2013-01_2014-12.nc")
    assert {"DIATO_glm", "DIATO_rf", "DIATO_dnn", "DIATO_dnn_sd_log10"} <= set(nc.data_vars)
    for dom in ["caja_completa", "golfo_total", "golfo_costa", "golfo_oceano"]:
        br = pd.read_csv(out / dom / "compare_breaks.csv")
        assert set(br["series"]) == {"globcolour", "glm", "rf", "dnn"}
        diff = pd.read_csv(out / dom / "compare_breaks_diff.csv")
        assert set(diff["model"]) == {"glm", "rf", "dnn"}
        assert set(diff["test"]) == {"forced", "pettitt"}
    assert (out / "caja_completa" / "fig_compare_GREEN.png").exists()
    assert (out / "compare_breaks_diff_domains.csv").exists()
    stab = pd.read_csv(out / "eof_stability.csv")
    assert stab.groupby("mode")["abs_cosine"].mean().iloc[:2].min() > 0.95
