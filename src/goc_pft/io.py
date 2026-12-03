"""Reading and writing PFT fields."""

from __future__ import annotations

from pathlib import Path

import xarray as xr

_COORD_ALIASES = {"latitude": "lat", "longitude": "lon"}


def standardize(ds: xr.Dataset) -> xr.Dataset:
    """Rename coordinates to lat/lon, sort them ascending, normalize monthly time stamps."""
    ds = ds.rename({k: v for k, v in _COORD_ALIASES.items() if k in ds.dims or k in ds.coords})
    ds = ds.sortby(["lat", "lon"])
    if "time" in ds.coords:
        ds = ds.assign_coords(time=ds["time"].dt.floor("D").to_index().to_period("M").to_timestamp())
    return ds


def subset_region(ds: xr.Dataset, region: dict) -> xr.Dataset:
    return ds.sel(
        lat=slice(region["lat_min"], region["lat_max"]),
        lon=slice(region["lon_min"], region["lon_max"]),
    )


def open_pft(paths, variables: list[str], region: dict | None = None) -> xr.Dataset:
    """Open one or several NetCDF files with PFT variables and return a standardized dataset."""
    if isinstance(paths, (str, Path)):
        paths = sorted(Path().glob(str(paths))) if any(c in str(paths) for c in "*?[") else [paths]
    ds = xr.open_mfdataset([str(p) for p in paths], combine="by_coords") if len(paths) > 1 \
        else xr.open_dataset(str(paths[0]))
    missing = [v for v in variables if v not in ds]
    if missing:
        raise KeyError(f"Variables not found in {paths}: {missing}. Available: {list(ds.data_vars)}")
    ds = standardize(ds[variables])
    return subset_region(ds, region) if region else ds


def select_period(ds: xr.Dataset, start: str, end: str) -> xr.Dataset:
    return ds.sel(time=slice(start, end))


def write_netcdf(ds: xr.Dataset, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoding = {v: {"zlib": True, "complevel": 4} for v in ds.data_vars}
    ds.to_netcdf(path, encoding=encoding)
    return path
