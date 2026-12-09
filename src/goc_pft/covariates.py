"""Extra per-pixel inputs for the network: sea surface temperature and a Gulf/Pacific flag.

The pilot showed that the network's PROKAR error is a persistent, large-scale
pattern (overestimate in the Pacific off Baja California, underestimate inside
the Gulf), so the DNN can optionally see:

- ``sst``  : single-sensor monthly SST (degC), gap-filled where Rrs is valid;
- ``gulf`` : 1 inside the Gulf of California, 0 in the Pacific. The Gulf is the
  water connected to a seed point inside the Gulf once the mouth line
  (Cabo San Lucas - Cabo Corrientes) is closed.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from scipy import ndimage

from .io import subset_region
from .rrs import month_from_filename

# Gulf mouth: Cabo San Lucas -> Cabo Corrientes (lon, lat), and a point inside the Gulf.
DEFAULT_MOUTH = [[-109.91, 22.88], [-105.70, 20.40]]
DEFAULT_SEED = [-110.5, 26.5]


# ---------------------------------------------------------------- Gulf flag
def _segment_distance(lon2d, lat2d, a, b):
    """Distance (deg) from each grid point to the segment a-b."""
    p = np.stack([lon2d, lat2d], -1)
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[..., None] * ab), axis=-1)


def gulf_flag(water: xr.DataArray, mouth=None, seed=None) -> xr.DataArray:
    """1 for water connected to `seed` with the mouth line closed, 0 for other water, NaN on land.

    `water` is a boolean (lat, lon) DataArray. Pixels on the mouth line itself are
    assigned by the side of the line they fall on.
    """
    mouth = mouth or DEFAULT_MOUTH
    seed = seed or DEFAULT_SEED
    lat, lon = water["lat"].values, water["lon"].values
    lon2d, lat2d = np.meshgrid(lon, lat)
    step = max(np.abs(np.diff(lat)).min(), np.abs(np.diff(lon)).min())
    barrier = _segment_distance(lon2d, lat2d, mouth[0], mouth[1]) <= 0.75 * step
    w = water.values.astype(bool)
    labels, _ = ndimage.label(w & ~barrier)  # 4-connectivity: no diagonal leaks through the barrier
    i, j = np.abs(lat - seed[1]).argmin(), np.abs(lon - seed[0]).argmin()
    if labels[i, j] == 0:
        raise ValueError(f"Seed point {seed} is not on open water of the grid")
    gulf = labels == labels[i, j]
    # Barrier pixels: inside if on the Gulf (north-east) side of the mouth line.
    (x0, y0), (x1, y1) = mouth
    side = (x1 - x0) * (lat2d - y0) - (y1 - y0) * (lon2d - x0)  # > 0 left of a->b = north-east here
    gulf |= barrier & w & (side > 0)
    out = np.where(w, gulf.astype("float32"), np.nan)
    return xr.DataArray(out, coords={"lat": water["lat"], "lon": water["lon"]}, dims=("lat", "lon"), name="gulf")


def load_or_make_gulf_flag(path: str | Path, merged_file: str | Path, pft: str, region: dict) -> xr.DataArray:
    """Read the cached flag, or build it from the merged product's water mask and cache it."""
    path = Path(path)
    if path.exists():
        return xr.open_dataarray(path)
    from .io import open_pft

    teacher = open_pft(merged_file, [pft], region)
    water = teacher[pft].notnull().any("time").load()
    flag = gulf_flag(water, region.get("gulf_mouth"), region.get("gulf_seed"))
    path.parent.mkdir(parents=True, exist_ok=True)
    flag.to_netcdf(path)
    return flag


# ---------------------------------------------------------------- SST
def read_l3m_sst(path: str | Path, region: dict, var: str = "sst") -> xr.DataArray:
    """One monthly L3m SST file -> DataArray (lat, lon) in degC, subset to region."""
    with xr.open_dataset(path) as ds:
        ds = ds.rename({k: v for k, v in {"latitude": "lat", "longitude": "lon"}.items() if k in ds.dims})
        da = subset_region(ds[var].sortby(["lat", "lon"]).to_dataset(), region)[var].astype("float32").load()
    return da


def stack_sst(files: list[str | Path], region: dict, var: str = "sst") -> xr.Dataset:
    """Monthly L3m SST files -> Dataset with sst(time, lat, lon)."""
    by_month = {month_from_filename(f): read_l3m_sst(f, region, var) for f in files}
    months = sorted(by_month)
    # Files carry float32 coordinates that differ in the 5th decimal: put every month on
    # the first month's grid, otherwise concat takes the union and duplicates the grid.
    ref = by_month[months[0]]
    grid = {"lat": ref["lat"].values.astype("float64"), "lon": ref["lon"].values.astype("float64")}
    step = float(np.abs(np.diff(grid["lat"])).min())
    da = xr.concat([by_month[t].assign_coords(lat=by_month[t]["lat"].astype("float64"),
                                              lon=by_month[t]["lon"].astype("float64"))
                    .reindex(grid, method="nearest", tolerance=0.25 * step).expand_dims(time=[t])
                    for t in months], dim="time")
    da.name = "sst"
    da.attrs = {"units": "degC", "long_name": "Sea surface temperature (daytime, 11 um)"}
    return da.to_dataset()


def fill_gaps(field: xr.DataArray, max_iter: int = 10) -> xr.DataArray:
    """Fill NaN per time step with the mean of valid 3x3 neighbours (repeated), then the field mean."""
    out = field.values.astype("float64").copy()
    k = np.ones((3, 3))
    for t in range(out.shape[0]):
        a = out[t]
        for _ in range(max_iter):
            miss = ~np.isfinite(a)
            if not miss.any():
                break
            v = np.where(miss, 0.0, a)
            n = ndimage.convolve((~miss).astype(float), k, mode="constant")
            s = ndimage.convolve(v, k, mode="constant")
            fill = miss & (n > 0)
            a[fill] = s[fill] / n[fill]
        if (~np.isfinite(a)).any():
            a[~np.isfinite(a)] = np.nanmean(a) if np.isfinite(a).any() else np.nan
        out[t] = a
    return field.copy(data=out.astype("float32"))


# ---------------------------------------------------------------- table columns
def needed(dnn_cfg: dict, extra_features: list[str] | None = None) -> tuple[bool, bool]:
    """(sst, gulf) columns needed by the dnn config and/or the glm/rf extra_features."""
    extra = set(extra_features or [])
    return (bool(dnn_cfg.get("use_sst", False)) or "sst" in extra,
            bool(dnn_cfg.get("use_gulf", False)) or "gulf" in extra)


def needed_by_models(models) -> tuple[bool, bool]:
    """(sst, gulf) columns needed by any fitted model (dnn: its cfg; glm/rf: its extra features)."""
    flags = [needed(m.cfg) if hasattr(m, "nets") else needed({}, getattr(m, "extra", []))
             for m in models]
    return any(f[0] for f in flags), any(f[1] for f in flags)


def add_covariates(df: pd.DataFrame, cfg: dict, sensor: str, grid: xr.DataArray,
                   sst: bool = True, gulf: bool = True) -> pd.DataFrame:
    """Add `sst` and/or `gulf` columns to a pixel-month table built on `grid`'s (lat, lon)."""
    from .rrs import align_to

    keys = pd.MultiIndex.from_arrays([pd.to_datetime(df["time"]), df["lat"], df["lon"]], names=["time", "lat", "lon"])
    if sst:
        sc = cfg["eof_pft"]["sensors"][sensor]
        field = xr.open_dataset(sc["sst_file"])["sst"]
        times = pd.to_datetime(df["time"].unique())
        missing = sorted(set(times) - set(pd.to_datetime(field["time"].values)))
        if missing:
            raise ValueError(f"No SST for {len(missing)} months, e.g. {missing[0]:%Y-%m}: run eof_01_download_sst.py")
        field = fill_gaps(align_to(field.sel(time=times), grid))
        s = field.to_series()
        df["sst"] = s.reindex(keys).to_numpy()
    if gulf:
        flag = load_or_make_gulf_flag(cfg["paths"]["processed"] / "gulf_flag.nc", cfg["paths"]["merged_file"],
                                      cfg["pft"]["variables"][0], cfg["region"])
        flag = align_to(flag, grid)
        g = flag.to_series()
        df["gulf"] = g.reindex(pd.MultiIndex.from_arrays([df["lat"], df["lon"]], names=["lat", "lon"])).fillna(0.0).to_numpy()
    return df
