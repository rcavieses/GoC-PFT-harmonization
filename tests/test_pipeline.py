"""Tests on synthetic fields with a known OLCI-vs-merged bias."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr
import yaml

from goc_pft import model as rf
from goc_pft.config import load_config
from goc_pft.features import build_table, scale_coord
from goc_pft.homogeneity import deseasonalize, forced_break, pettitt, regional_series
from goc_pft.validation import block_ids, cross_validate, metrics

REPO = Path(__file__).resolve().parents[1]
PFTS = ["GREEN", "PICO"]


def synthetic(start, months, seed=0, biased=False):
    """Fields on a small GoC-like grid; `biased` applies a spatially varying OLCI distortion."""
    rng = np.random.default_rng(seed)
    lat = np.round(np.arange(22.0, 30.0, 0.25), 3)
    lon = np.round(np.arange(-114.0, -106.0, 0.25), 3)
    time = pd.date_range(start, periods=months, freq="MS")
    la = lat[None, :, None]
    ds = xr.Dataset(coords={"time": time, "latitude": lat, "longitude": lon})
    for k, v in enumerate(PFTS):
        season = 0.3 * np.sin(2 * np.pi * time.month.to_numpy() / 12)[:, None, None]
        log_true = -1.0 - 0.05 * k + 0.04 * (la - 26) + season + rng.normal(0, 0.15, (months, lat.size, lon.size))
        if biased:
            # OLCI compresses the range and is biased high toward the north
            log_true = 0.8 * log_true + 0.03 * (la - 22) + 0.1
        field = 10 ** log_true
        field[:, :2, :2] = np.nan  # "land"
        ds[v] = (("time", "latitude", "longitude"), field)
    return ds


@pytest.fixture
def cfg():
    c = load_config()
    c["model"]["n_jobs"] = 1
    return c


def test_scale_coord():
    assert np.allclose(scale_coord([20, 26, 32], 20, 32), [-1, 0, 1])


def test_block_ids():
    ids = block_ids([22.1, 22.9, 23.1], [-110.5, -110.1, -110.5], 1.0)
    assert ids[0] == ids[1] != ids[2]


def test_correction_reduces_error(cfg):
    truth = synthetic("2016-05-01", 12, seed=1).rename(latitude="lat", longitude="lon")
    olci = synthetic("2016-05-01", 12, seed=1, biased=True).rename(latitude="lat", longitude="lon")
    df = build_table(olci["GREEN"], truth["GREEN"], cfg)
    assert df[["log_olci", "y"]].notna().all().all()
    for scheme in ["random_70_30", "leave_one_month_out", "spatial_blocks"]:
        cv = cross_validate(df, cfg["model"], cfg["validation"], scheme)
        m = cv.groupby("kind")["rmsd_log"].mean()
        assert m["corrected"] < m["uncorrected"], scheme


def test_correct_field_keeps_grid_and_gaps(cfg):
    truth = synthetic("2016-05-01", 12, seed=2).rename(latitude="lat", longitude="lon")
    olci = synthetic("2016-05-01", 12, seed=2, biased=True).rename(latitude="lat", longitude="lon")
    model = rf.fit(build_table(olci["PICO"], truth["PICO"], cfg), cfg["model"])
    out = rf.correct_field(model, olci["PICO"], cfg)
    assert out.shape == olci["PICO"].shape
    assert out.isnull().equals(olci["PICO"].isnull())
    assert metrics(np.log10(truth["PICO"]).values[~out.isnull().values],
                   np.log10(out).values[~out.isnull().values])["rmsd_log"] < 0.25


def test_pettitt_and_forced_break():
    idx = pd.date_range("2005-01-01", periods=240, freq="MS")
    rng = np.random.default_rng(3)
    x = pd.Series(rng.normal(0, 1, idx.size), index=idx)
    x[idx >= "2016-05-01"] += 2.0
    res = pettitt(x)
    assert res["p"] < 0.01
    assert abs((res["change_time"] - pd.Timestamp("2016-05-01")).days) < 100
    fb = forced_break(x, "2016-05", 24)
    assert fb["p"] < 0.01 and fb["step"] > 1
    assert abs(deseasonalize(x).groupby(idx.month).mean()).max() < 1e-12


def test_regional_series_ignores_nan():
    ds = synthetic("2010-01-01", 3).rename(latitude="lat", longitude="lon")
    s = regional_series(ds["GREEN"])
    assert len(s) == 3 and s.notna().all()


def test_scripts_end_to_end(tmp_path):
    """Run 02 -> 03 -> 04 on synthetic files (no download)."""
    raw = tmp_path / "raw"
    raw.mkdir()
    merged = synthetic("2014-01-01", 48, seed=4)
    olci = synthetic("2016-04-01", 22, seed=5, biased=True)
    # merged record after the transition is OLCI-based in the real product
    merged.to_netcdf(raw / "merged.nc")
    olci.to_netcdf(raw / "olci.nc")
    target = synthetic("2016-04-01", 22, seed=5).sel(time=slice("2016-05", "2017-04"))
    target.to_netcdf(raw / "target.nc")

    c = yaml.safe_load((REPO / "config" / "config.yaml").read_text())
    c["pft"]["variables"] = PFTS
    c["model"]["n_jobs"] = 1
    c["paths"].update({
        "merged_file": str(raw / "merged.nc"), "olci_file": str(raw / "olci.nc"),
        "target": str(raw / "target.nc"), "harmonized_file": str(tmp_path / "harmonized.nc"),
        "models": str(tmp_path / "models"), "results": str(tmp_path / "results"),
    })
    c["homogeneity"]["window_months"] = 12
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml.safe_dump(c))

    for script in ["02_train.py", "03_apply.py", "04_homogeneity.py"]:
        r = subprocess.run([sys.executable, str(REPO / "scripts" / script), "--config", str(cfg_file)],
                           capture_output=True, text=True)
        assert r.returncode == 0, f"{script}\n{r.stdout}\n{r.stderr}"

    h = xr.open_dataset(tmp_path / "harmonized.nc")
    assert set(PFTS) <= set(h.data_vars)
    assert pd.Timestamp(h.time.values[0]) == pd.Timestamp("2014-01-01")
    assert pd.Timestamp(h.time.values[-1]) == pd.Timestamp("2018-01-01")
    for f in ["cv_summary.csv", "homogeneity_pettitt.csv", "homogeneity_forced.csv", "fig_regional_series.png"]:
        assert (tmp_path / "results" / f).exists()
