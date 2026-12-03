"""NASA OB.DAAC L3m remote-sensing reflectance (Rrs) handling."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from .io import subset_region

_BAND_RE = re.compile(r"^Rrs_(\d{3})$")
_DATE_RE = re.compile(r"\.(\d{8})_(\d{8})\.")


def month_from_filename(path: str | Path) -> pd.Timestamp:
    """First day of the month of an L3m monthly file (e.g. AQUA_MODIS.20130101_20130131.L3m...)."""
    m = _DATE_RE.search(Path(path).name)
    if not m:
        raise ValueError(f"No YYYYMMDD_YYYYMMDD period in file name: {path}")
    return pd.Timestamp(m.group(1)).to_period("M").to_timestamp()


def read_l3m(path: str | Path, region: dict, bands: list[int] | None = None) -> xr.DataArray:
    """Read the Rrs_<band> variables of one L3m file -> DataArray (band, lat, lon), subset to region."""
    with xr.open_dataset(path) as ds:
        found = {int(m.group(1)): v for v in ds.data_vars if (m := _BAND_RE.match(v))}
        if bands is not None:
            found = {b: v for b, v in found.items() if b in bands}
        if not found:
            raise KeyError(f"No Rrs variables {bands or ''} in {path}")
        ds = ds.rename({k: v for k, v in {"latitude": "lat", "longitude": "lon"}.items() if k in ds.dims})
        ds = subset_region(ds.sortby(["lat", "lon"]), region)
        arr = xr.concat([ds[found[b]].astype("float32") for b in sorted(found)], dim="band")
        arr = arr.assign_coords(band=sorted(found)).load()
    arr.name = "Rrs"
    arr.attrs = {"units": "sr-1", "long_name": "Remote sensing reflectance"}
    return arr


def stack_monthly(files: list[str | Path], region: dict, bands: list[int]) -> xr.Dataset:
    """Combine per-band, per-month L3m files into one Dataset with Rrs(time, band, lat, lon)."""
    by_month: dict[pd.Timestamp, list[xr.DataArray]] = {}
    for f in files:
        by_month.setdefault(month_from_filename(f), []).append(read_l3m(f, region, bands))
    months = []
    for t in sorted(by_month):
        da = xr.concat(by_month[t], dim="band").sortby("band")
        da = da.groupby("band").first()  # in case a band appears in several files
        months.append(da.expand_dims(time=[t]))
    rrs = xr.concat(months, dim="time").reindex(band=bands)
    missing = [b for b in bands if rrs.sel(band=b).isnull().all()]
    if missing:
        raise ValueError(f"Bands without data: {missing}")
    return rrs.to_dataset(name="Rrs")


def align_to(rrs: xr.DataArray, target: xr.DataArray, tolerance_deg: float = 0.01) -> xr.DataArray:
    """Put Rrs on the target (lat, lon) grid by nearest neighbour; both are ~1/24 deg lattices."""
    return rrs.reindex(lat=target["lat"], lon=target["lon"], method="nearest", tolerance=tolerance_deg)


def valid_spectra(rrs: xr.DataArray) -> xr.DataArray:
    """True where every band is finite (negative Rrs allowed, as in standardized EOF input)."""
    return np.isfinite(rrs).all("band")
