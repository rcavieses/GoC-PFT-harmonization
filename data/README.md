# Data

This folder is ignored by git except for this file.

| File | Content | Source |
|---|---|---|
| `raw/merged_pft_4km_monthly.nc` | GlobColour multi-sensor PFTs, monthly, 4 km, 2002-07 → 2025-12 | `scripts/01_download_cmems.py` (`cmems_obs-oc_glo_bgc-plankton_my_l4-multi-4km_P1M`) |
| `raw/olci_pft_4km_monthly.nc` | GlobColour OLCI PFTs, monthly, 4 km, 2016-04 → 2025-12 | `scripts/01_download_cmems.py` (`cmems_obs-oc_glo_bgc-plankton_my_l4-olci-4km_P1M`) |
| `raw/modisa_rrs_4km_monthly.nc` | MODIS-Aqua Rrs(time, band, lat, lon), L3m monthly 4 km, study region | `scripts/eof_01_download_rrs.py --sensor modisa` |
| `raw/viirsn_rrs_4km_monthly.nc` | VIIRS-SNPP Rrs(time, band, lat, lon), L3m monthly 4 km, study region | `scripts/eof_01_download_rrs.py --sensor viirsn` |
| `target/merged_pft_overlap.nc` | Merged-sensor PFTs for 2016-05 → 2017-04 on the same 4 km grid (training target) | **Not public.** Request from AWI (Xi et al. 2025) or generate it (see main README) |
| `processed/pft_harmonized_4km_monthly.nc` | Harmonized series | `scripts/03_apply.py` |

Expected format: NetCDF, dimensions `time`, `lat`/`latitude`, `lon`/`longitude`,
one variable per PFT with the CMEMS names (e.g. `DIATO`, `GREEN`, `PICO`), units mg m-3.
Optional masks: a GeoJSON polygon of the Gulf and a bathymetry NetCDF (paths in `config/config.yaml`).
