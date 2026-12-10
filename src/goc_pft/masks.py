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


def shapefile_mask(lat: xr.DataArray, lon: xr.DataArray, shp_file: str | Path) -> xr.DataArray:
    """True for grid cells whose centre falls inside the union of the shapefile polygons.

    Same test as the manuscript (pyshp + shapely.contains_xy on pixel centres); with
    regionmarinamx.shp it keeps 13,928 pixels of the GlobColour 4 km grid.
    """
    import shapefile
    import shapely
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    geoms = []
    for shp in shapefile.Reader(str(shp_file)).shapes():
        parts = list(shp.parts) + [len(shp.points)]
        rings = [shp.points[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]
        geoms.append(Polygon(rings[0], rings[1:]))
    lon2d, lat2d = np.meshgrid(lon.values, lat.values)
    inside = shapely.contains_xy(unary_union(geoms), lon2d, lat2d)
    return xr.DataArray(inside, coords={"lat": lat, "lon": lon}, dims=("lat", "lon"))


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


def land_from_product(ds: xr.Dataset, variables: list[str] | None = None) -> xr.DataArray:
    """Land (or never-observed) pixels: NaN in every month of every variable of the product."""
    names = variables or [v for v in ds.data_vars if {"lat", "lon"} <= set(ds[v].dims)]
    valid = xr.concat([ds[v].notnull().any("time") if "time" in ds[v].dims else ds[v].notnull()
                       for v in names], dim="v").any("v")
    return ~valid


def coast_distance_km(land: xr.DataArray) -> xr.DataArray:
    """Distance (km) from each water pixel to the nearest land pixel; NaN on land.

    Euclidean distance transform on the regular lat/lon grid with the pixel size in km
    (north-south: dlat * 111.32 km; east-west: dlon * 111.32 km * cos(mean latitude)).
    """
    from scipy import ndimage

    lat, lon = land["lat"].values, land["lon"].values
    dy = abs(float(np.median(np.diff(lat)))) * 111.32
    dx = abs(float(np.median(np.diff(lon)))) * 111.32 * np.cos(np.deg2rad(float(np.mean(lat))))
    water = ~land.values.astype(bool)
    dist = ndimage.distance_transform_edt(water, sampling=(dy, dx))
    out = xr.DataArray(dist, coords=land.coords, dims=land.dims, name="coast_distance_km")
    return out.where(water)


def domain_masks(ds: xr.Dataset, domains_cfg: dict, variables: list[str] | None = None) -> dict[str, xr.DataArray]:
    """Boolean masks (lat, lon) of the comparison domains.

    caja_completa: every water pixel of the box; golfo_total: water inside the Gulf polygon;
    golfo_costa / golfo_oceano: golfo_total within / beyond `coast_km` of land, plus
    golfo_costa_<km>km / golfo_oceano_<km>km for each `coast_km_sensitivity` threshold.
    """
    land = land_from_product(ds, variables)
    water = ~land
    dist = coast_distance_km(land)
    out = {"caja_completa": water}
    poly = domains_cfg.get("gulf_polygon")
    if poly:
        gulf = water & polygon_mask(ds["lat"], ds["lon"], poly)
        out["golfo_total"] = gulf
        km = float(domains_cfg.get("coast_km", 25))
        out["golfo_costa"] = gulf & (dist <= km)
        out["golfo_oceano"] = gulf & (dist > km)
        for k in domains_cfg.get("coast_km_sensitivity", []) or []:
            out[f"golfo_costa_{int(k)}km"] = gulf & (dist <= k)
            out[f"golfo_oceano_{int(k)}km"] = gulf & (dist > k)
    shp = domains_cfg.get("manuscript_polygon")
    if shp:
        # The manuscript's polygon, on every pixel centre inside it (L4 land pixels included,
        # as in the manuscript; they simply have no data).
        out["poligono_manuscrito"] = shapefile_mask(ds["lat"], ds["lon"], shp)
    return {k: v.rename(k) for k, v in out.items()}
