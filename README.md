# GoC-PFT-harmonization

Regional machine-learning harmonization of Copernicus-GlobColour phytoplankton
functional types (PFT) across the April/May 2016 merged-to-OLCI transition in the
Gulf of California, adapting Xi et al. (2025).

## Why

The GlobColour PFT record changes source and algorithm between April and May 2016:
PFTs come from the multi-sensor merged product (SeaWiFS, MODIS-Aqua, MERIS, VIIRS)
up to April 2016 and from OLCI (Sentinel-3A/B) afterwards. The two retrievals were
trained on different sensors and match-up sets, so the series has artificial steps
(May 2016, and possibly May 2018 when OLCI-B enters). In the Gulf of California the
steps are strongest for green algae (chlorophytes) and picoplankton, concentrated
near the coast.

Xi et al. (2025) documented the inconsistency globally and corrected it with one
random forest per PFT trained on the overlap year May 2016 – April 2017. This
repository reproduces that approach at regional scale and resolution.

## Method

| | Xi et al. (2025) | This repository |
|---|---|---|
| Training period | May 2016 – Apr 2017 | same |
| Predictors | scaled lat, scaled lon, log10(OLCI PFT) | same (seasonal term optional) |
| Target | log10(merged PFT) | same |
| Model | random forest, 30 trees, one per PFT | same (configurable) |
| Resolution | monthly, 25 km | monthly, **4 km** |
| Validation | random 70/30 split | 70/30 **plus leave-one-month-out and spatial blocks** (4 km pixels are strongly autocorrelated) |
| Domain | global open ocean | Gulf of California with optional polygon and depth (> 200 m) masks |

After correction, the regional series are tested again for homogeneity (Pettitt
test and forced-break tests at 2016-05 and 2018-05), because the training year is
OLCI-A only and the 2018 step may remain.

## Data

See [`data/README.md`](data/README.md). The merged-sensor PFTs for the overlap year
(the training target) are **not distributed by CMEMS**; Xi et al. produced them in
their own archive. Two ways to obtain them:

1. Request the merged PFTs for May 2016 – April 2017 (or the corrected series) from
   the authors at AWI.
2. Generate a single-sensor target by applying the EOF algorithm of Xi et al. (2020)
   to MODIS-Aqua reflectances, trained with in situ HPLC pigments. This also yields a
   single-sensor 2002–2025 PFT series.

April 2016 is present in both public CMEMS datasets and can serve as an independent
sanity check, provided both carry PFTs for that month.

## Usage

```bash
conda env create -f environment.yml
conda activate goc-pft
copernicusmarine login                    # once

python scripts/01_download_cmems.py       # merged + OLCI, monthly 4 km
# place the overlap-year target at data/target/merged_pft_overlap.nc
python scripts/02_train.py                # models/ + results/cv_*.csv
python scripts/03_apply.py                # data/processed/pft_harmonized_4km_monthly.nc
python scripts/04_homogeneity.py          # results/homogeneity_*.csv + figure
```

All settings (region, PFT list, periods, model, validation) are in
[`config/config.yaml`](config/config.yaml). Every script accepts `--config` and
`--pfts` (e.g. `--pfts GREEN PICO`).

Tests run on synthetic fields with a known OLCI bias:

```bash
pytest
```

## Structure

```
config/config.yaml      settings
scripts/01–04           download, train + cross-validate, apply, homogeneity
src/goc_pft/            io, masks, features, model, validation, homogeneity
tests/                  synthetic tests, including an end-to-end run of scripts 02–04
```

## Known limitations

- The training year follows the 2014–2016 warm anomaly in the Gulf, so the learned
  relationship may not hold in typical years.
- Xi et al. report the weakest correction for green algae (OLCI–merged R² < 0.7);
  expect the same here.
- The correction does not address changes before 2016 (e.g. the 2012 diatom break).
- PFT algorithms were developed for open-ocean waters; shallow and coastal Case 2
  pixels should stay masked.

## References

- Xi, H., Bretagnon, M., Mehdipour, E., Demaria, J., Mangin, A., & Bracher, A. (2025).
  *State of the Planet*, 6-osr9, 7. https://sp.copernicus.org/articles/6-osr9/7/2025/
- Xi, H., Losa, S. N., Mangin, A., Soppa, M. A., Garnesson, P., Demaria, J., Liu, Y.,
  d'Andon, O. H. F., & Bracher, A. (2020). Global retrieval of phytoplankton functional
  types based on empirical orthogonal functions using CMEMS GlobColour merged products
  and further extension to OLCI data. *Remote Sensing of Environment*, 240, 111704.
  https://doi.org/10.1016/j.rse.2020.111704
- Copernicus Marine Service: OCEANCOLOUR_GLO_BGC_L4_MY_009_104.
  https://data.marine.copernicus.eu/product/OCEANCOLOUR_GLO_BGC_L4_MY_009_104

## Status

Initial scaffold: pipeline and tests are in place; waiting for the overlap-year target.
