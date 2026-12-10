"""Monthly GlobColour PFTs from the L3 daily product, aggregated as in the manuscript.

Product OCEANCOLOUR_GLO_BGC_L3_MY_009_103, dataset cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D.
The dataset has no subset service (only original global files of 50-230 MB per day), so each daily
file is opened over HTTPS from the public Copernicus Marine S3 store and only the chunks of the
study box are read. Per pixel and month: mean of the valid days (NaN-skipping mean over time, the
same as the manuscript's `da.isel(time=days).mean("time")`) and the number of valid days.

The output grid is taken from the L4 monthly file (paths.merged_file), so L3 and L4 align pixel by pixel.
Months are written to <raw>/l3_monthly_parts/YYYY-MM.nc (resumable), then stacked into --out.

Usage:
    python scripts/l3_01_download_monthly.py --start 2002-07 --end 2025-12 [--workers 12]
"""

import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import fsspec
import numpy as np
import pandas as pd
import xarray as xr

from goc_pft.config import load_config

DATASET = "cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D"
BASE = ("https://s3.waw3-1.cloudferro.com/mdl-native-16/native/OCEANCOLOUR_GLO_BGC_L3_MY_009_103/"
        f"{DATASET}_{{version}}/{{y:04d}}/{{m:02d}}/{{ymd}}_{DATASET}.nc")
VARS = ["CHL", "DIATO", "DINO", "GREEN", "HAPTO", "PROKAR", "PROCHLO", "MICRO", "NANO", "PICO"]


def read_day(url, lat, lon, retries=4):
    """Return a (n_vars, n_lat, n_lon) float32 array, or None if the day does not exist."""
    fs = fsspec.filesystem("https")
    for k in range(retries):
        try:
            if not fs.exists(url):
                return None
            with fs.open(url, block_size=2 ** 18, cache_type="readahead") as f:
                ds = xr.open_dataset(f, engine="h5netcdf")
                sub = ds[VARS].isel(time=0).sel(lat=lat, lon=lon, method="nearest", tolerance=1e-3)
                arr = np.stack([sub[v].values.astype("float32") for v in VARS])
                ds.close()
            return arr
        except FileNotFoundError:
            return None
        except Exception as e:  # network hiccups: retry with backoff
            if k == retries - 1:
                raise RuntimeError(f"{url}: {e}") from e
            time.sleep(5 * (k + 1))


def month_file(ym, lat, lon, version, workers):
    days = pd.date_range(ym.start_time, ym.end_time, freq="D")
    urls = [BASE.format(version=version, y=d.year, m=d.month, ymd=d.strftime("%Y%m%d")) for d in days]
    # Processes, not threads: h5py serializes all HDF5 calls behind a global lock.
    with ProcessPoolExecutor(workers) as ex:
        arrs = [a for a in ex.map(partial(read_day, lat=lat, lon=lon), urls) if a is not None]
    shape = (len(VARS), len(lat), len(lon))
    if arrs:
        A = np.stack(arrs)                       # (days, vars, lat, lon)
        n = np.isfinite(A).sum(axis=0)
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = np.where(n > 0, np.nansum(A, axis=0) / np.maximum(n, 1), np.nan).astype("float32")
    else:
        mean, n = np.full(shape, np.nan, "float32"), np.zeros(shape, int)
    t = [pd.Timestamp(ym.start_time)]
    data = {v: (("time", "lat", "lon"), mean[i][None]) for i, v in enumerate(VARS)}
    data["n_valid_days"] = (("time", "lat", "lon"), n[VARS.index("DIATO")][None].astype("int16"))
    data["n_valid_days_CHL"] = (("time", "lat", "lon"), n[0][None].astype("int16"))
    ds = xr.Dataset(data, coords={"time": t, "lat": lat, "lon": lon})
    ds.attrs.update(n_files=len(arrs), n_days_in_month=len(days))
    return ds


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None)
    ap.add_argument("--start", default="2002-07")
    ap.add_argument("--end", default="2025-12")
    ap.add_argument("--version", default="202611", help="Dataset version (copernicusmarine describe)")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", default=None, help="Default: <raw>/globcolour_l3_pft_4km_monthly.nc")
    args = ap.parse_args()
    cfg = load_config(args.config)
    raw = Path(cfg["paths"]["raw"])
    parts = raw / "l3_monthly_parts"; parts.mkdir(parents=True, exist_ok=True)
    out = Path(args.out) if args.out else raw / "globcolour_l3_pft_4km_monthly.nc"

    with xr.open_dataset(cfg["paths"]["merged_file"]) as g:
        lat = g["lat" if "lat" in g.coords else "latitude"].values
        lon = g["lon" if "lon" in g.coords else "longitude"].values

    for ym in pd.period_range(args.start, args.end, freq="M"):
        p = parts / f"{ym}.nc"
        if p.exists():
            continue
        t0 = time.time()
        ds = month_file(ym, lat, lon, args.version, args.workers)
        ds.attrs.update(source=DATASET, version=args.version)
        ds.to_netcdf(p.with_suffix(".tmp"))
        p.with_suffix(".tmp").replace(p)
        frac = float((ds.n_valid_days > 0).mean())
        print(f"{ym}: {ds.attrs['n_files']} days, {100 * frac:.1f}% px with data, {time.time() - t0:.0f} s", flush=True)

    files = [parts / f"{ym}.nc" for ym in pd.period_range(args.start, args.end, freq="M")]
    ds = xr.open_mfdataset(files, combine="by_coords").load()
    ds.attrs.update(source=DATASET, version=args.version,
                    aggregation="per pixel and month: mean of valid days; n_valid_days = days with valid DIATO")
    tmp = out.with_suffix(".tmp.nc")
    ds.to_netcdf(tmp); tmp.replace(out)
    print(f"Wrote {out} {dict(ds.sizes)}", flush=True)


if __name__ == "__main__":
    main()
