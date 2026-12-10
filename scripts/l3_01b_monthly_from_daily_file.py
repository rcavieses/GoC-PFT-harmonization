"""Monthly GlobColour PFTs from a local L3 daily NetCDF (the manuscript's subset), same output as
l3_01_download_monthly.py.

Input: the daily files of the manuscript (data/raw/pft_golfo_california_2000_2024.nc and _2025.nc of
the ocean_primary_production repository; product cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D,
version of the manuscript). Per pixel and month: mean of the valid days (same as the manuscript's
`da.isel(time=days).mean("time")`) and number of valid days, cut to the study box. Optionally also
cuts the manuscript's masks file (mascaras.npz: polygon, depth, distance to coast) to the same box.

Only needs numpy, pandas and xarray (runs in the manuscript's environment).

Usage:
  python l3_01b_monthly_from_daily_file.py --daily a.nc b.nc --out l3_monthly.nc \
      [--masks mascaras.npz] [--start 2002-07 --end 2025-12] [--box -115.5 -104.5 20 32]
"""

import argparse
import time

import numpy as np
import pandas as pd
import xarray as xr

VARS = ["CHL", "DIATO", "DINO", "GREEN", "HAPTO", "PROKAR", "PROCHLO", "MICRO", "NANO", "PICO"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daily", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--masks", default=None)
    ap.add_argument("--start", default="2002-07")
    ap.add_argument("--end", default="2025-12")
    ap.add_argument("--box", nargs=4, type=float, default=[-115.5, -104.5, 20.0, 32.0],
                    metavar=("LON_MIN", "LON_MAX", "LAT_MIN", "LAT_MAX"))
    a = ap.parse_args()
    lon0, lon1, lat0, lat1 = a.box

    months = []
    for f in a.daily:
        ds = xr.open_dataset(f)
        la, lo = ds["latitude"].values, ds["longitude"].values
        ilat = np.where((la >= lat0) & (la <= lat1))[0]
        ilon = np.where((lo >= lon0) & (lo <= lon1))[0]
        sub = ds[VARS].isel(latitude=slice(ilat.min(), ilat.max() + 1), longitude=slice(ilon.min(), ilon.max() + 1))
        times = pd.DatetimeIndex(ds.time.values)
        for ym in times.to_period("M").unique():
            if ym < pd.Period(a.start, "M") or ym > pd.Period(a.end, "M"):
                continue
            t0 = time.time()
            idx = np.where((times.year == ym.year) & (times.month == ym.month))[0]
            block = sub.isel(time=idx).load()
            data = {}
            for v in VARS:
                x = block[v].values
                n = np.isfinite(x).sum(axis=0)
                with np.errstate(invalid="ignore"):
                    data[v] = np.where(n > 0, np.nansum(x, axis=0) / np.maximum(n, 1), np.nan).astype("float32")
                if v == "DIATO":
                    data["n_valid_days"] = n.astype("int16")
                if v == "CHL":
                    data["n_valid_days_CHL"] = n.astype("int16")
            m = xr.Dataset({k: (("lat", "lon"), d) for k, d in data.items()},
                           coords={"lat": sub["latitude"].values, "lon": sub["longitude"].values})
            months.append(m.expand_dims(time=[pd.Timestamp(ym.start_time)]))
            print(f"{ym}: {len(idx)} days, {time.time() - t0:.0f} s", flush=True)
        ds.close()

    out = xr.concat(months, "time").sortby("lat").sortby("time")
    out.attrs.update(source="cmems_obs-oc_glo_bgc-plankton_my_l3-multi-4km_P1D (manuscript daily files)",
                     files=" ".join(a.daily),
                     aggregation="per pixel and month: mean of valid days; n_valid_days = days with valid DIATO")
    enc = {v: {"zlib": True, "complevel": 4} for v in out.data_vars}
    out.to_netcdf(a.out, encoding=enc)
    print(f"Wrote {a.out} {dict(out.sizes)}", flush=True)

    if a.masks:
        Z = np.load(a.masks)
        la, lo = Z["lat"], Z["lon"]
        ilat = np.where((la >= lat0) & (la <= lat1))[0]
        ilon = np.where((lo >= lon0) & (lo <= lon1))[0]
        sl = (slice(ilat.min(), ilat.max() + 1), slice(ilon.min(), ilon.max() + 1))
        M = xr.Dataset({k.replace(" ", "_"): (("lat", "lon"), Z[k][sl]) for k in Z.files if Z[k].ndim == 2},
                       coords={"lat": la[sl[0]], "lon": lo[sl[1]]}).sortby("lat")
        M.attrs["source"] = a.masks
        mout = a.out.replace(".nc", "_masks.nc")
        M.to_netcdf(mout)
        print(f"Wrote {mout}; m_completo in box: {int(M['m_completo'].sum())} of {int(Z['m_completo'].sum())}")


if __name__ == "__main__":
    main()
