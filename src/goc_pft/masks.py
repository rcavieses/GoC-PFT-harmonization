"""Spatial masks: Gulf polygon and minimum depth."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import xarray as xr
from matplotlib.path import Path as MplPath


def polygon_mask(lat: xr.DataArray, lon: xr.DataArray, geojson_file: str | Path) -> xr.DataArray:
    """True for grid cells whose centre falls inside any polygon of a GeoJSON file."""
    with open(geojson_file, encoding="utf-8") as fh:
        gj = json.load(fh)
    features = gj["features"] if gj.get("type") == "FeatureCollection" else [gj]
    lon2d, lat2d = np.meshgrid(lon.values, lat.values)
    pts = np.column_stack([lon2d.ravel(), lat2d.ravel()])
    inside = np.zeros(len(pts), dtype=bool)
    for feat in features:
        geom = feat.get("geometry", feat)
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            inside |= MplPath(np.asarray(poly[0])).contains_points(pts)
    return xr.DataArray(inside.reshape(lon2d.shape), coords={"lat": lat, "lon": lon}, dims=("lat", "lon"))


def depth_mask(lat: xr.DataArray, lon: xr.DataArray, bathy_file: str | Path,
               var: str = "elevation", min_depth_m: float = 200.0) -> xr.DataArray:
    """True where the sea floor is deeper than min_depth_m (elevation <= -min_depth_m)."""
    bathy = xr.open_dataset(bathy_file)[var]
    bathy = bathy.rename({k: v for k, v in {"latitude": "lat", "longitude": "lon"}.items() if k in bathy.dims})
    bathy = bathy.interp(lat=lat, lon=lon, method="nearest")
    return bathy <= -abs(min_depth_m)


def build_mask(ds: xr.Dataset, region: dict) -> xr.DataArray:
    """Combine the optional polygon and depth masks configured in `region`."""
    mask = xr.ones_like(ds["lat"] * ds["lon"], dtype=bool)
    if region.get("polygon_file"):
        mask &= polygon_mask(ds["lat"], ds["lon"], region["polygon_file"])
    if region.get("bathymetry_file"):
        mask &= depth_mask(ds["lat"], ds["lon"], region["bathymetry_file"],
                           region.get("bathymetry_var", "elevation"), region.get("min_depth_m", 200))
    return mask
