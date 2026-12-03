# GoC-PFT-harmonization

Regional machine-learning harmonization of Copernicus-GlobColour phytoplankton
functional types (PFT) across the April/May 2016 merged-to-OLCI transition in the
Gulf of California, adapting Xi et al. (2020, 2025).

## Why

The GlobColour PFT record changes source and algorithm between April and May 2016:
PFTs come from the multi-sensor merged product up to April 2016 and from OLCI
(Sentinel-3A/B) afterwards. The two retrievals were trained on different sensors
and match-up sets, so the series has artificial steps (May 2016, and possibly
May 2018 when OLCI-B enters). In the Gulf of California the steps are strongest
for green algae and picoplankton, concentrated near the coast.

The goal is a PFT series for the Gulf that is consistent with the merged product
**through the period affected by the artifact** (2016 onward).

## Approach

No in situ HPLC data are available for the Gulf, so the merged product itself is
the "teacher":

**Track A — single-sensor EOF-PFT (primary).**
Learn the mapping from single-sensor reflectance to the merged PFTs during the
period when the merged product is built only from MODIS-Aqua and VIIRS
(May 2012 – April 2016: after MERIS ended, before OLCI-only PFTs). Then apply it
to MODIS-Aqua and VIIRS reflectances, which continue unchanged through 2016.
The model follows Xi et al. (2020): each Rrs spectrum is standardized, decomposed
into EOFs, and log10(PFT) is regressed on the EOF scores with stepwise AIC
selection. Two alternatives are trained and validated on exactly the same splits:
a random forest on the EOF scores, and a deep-learning model (`dnn`): a
multi-output residual network that predicts all PFTs jointly from the full
spectrum (shape and brightness, plus month), with a mean and variance per PFT
(Gaussian likelihood) and a deep ensemble, so each pixel gets an uncertainty.
In the uncertain period (2016 onward) the three models are compared with each
other and with GlobColour, including forced-break tests at May 2016 and May 2018.

**Track B — OLCI correction (Xi et al. 2025).**
One random forest per PFT maps OLCI PFTs to merged-consistent values. With
Track A, it can be trained on a multi-year target instead of one year, and the
same code harmonizes VIIRS with MODIS over their 2012–2021 overlap.

### Roadmap

| Step | Period | Purpose | Status |
|---|---|---|---|
| 1. Pilot | train 2013, transfer test 2014 (MODIS-Aqua) | pipeline runs, model converges | ready to run |
| 2. Full teacher period | train 2012-05 → 2015-04, test 2015-05 → 2016-04 | robust model, seasonal/interannual transfer | same script, `--train/--test` |
| 3. Artifact period | apply to 2016 → 2021 (MODIS) and 2012 → 2025 (VIIRS); compare glm / rf / dnn / GlobColour | PFTs where the Copernicus product breaks | `eof_03_predict_compare.py` |
| 4. Sensor harmonization + homogeneity | VIIRS ↔ MODIS 2012–2021; Pettitt and forced breaks | continuous 2002–2025 series | Track B code in place |

**Pilot is successful if** cross-validation and 2014 transfer skill are similar
(no overfitting to 2013), the learning curve flattens before using all data, the
leading EOF loadings are stable under bootstrap (|cos| > 0.95), and no month shows
a large bias.

## Data

See [`data/README.md`](data/README.md).

| Data | Source | Script |
|---|---|---|
| GlobColour merged PFT, monthly 4 km | CMEMS `cmems_obs-oc_glo_bgc-plankton_my_l4-multi-4km_P1M` | `01_download_cmems.py` |
| GlobColour OLCI PFT, monthly 4 km | CMEMS `cmems_obs-oc_glo_bgc-plankton_my_l4-olci-4km_P1M` | `01_download_cmems.py` |
| MODIS-Aqua Rrs, L3m monthly 4 km (R2022.0) | NASA OB.DAAC `MODISA_L3m_RRS` | `eof_01_download_rrs.py` |
| VIIRS-SNPP Rrs, L3m monthly 4 km (R2022.0) | NASA OB.DAAC `VIIRSN_L3m_RRS` | `eof_01_download_rrs.py --sensor viirsn` |

Accounts: Copernicus Marine (`copernicusmarine login`) and NASA Earthdata
(`earthaccess` reads `~/.netrc` or asks).

## Usage

```bash
conda env create -f environment.yml
conda activate goc-pft

# Pilot (Track A)
python scripts/01_download_cmems.py
python scripts/eof_01_download_rrs.py --sensor modisa --start 2013-01 --end 2014-12
python scripts/eof_02_train_validate.py                  # results/eof_modisa_2013-01_2013-12/
python scripts/eof_01_download_rrs.py --sensor modisa --start 2015-01 --end 2018-12
python scripts/eof_03_predict_compare.py --period 2015-01 2018-12   # models vs GlobColour across 2016

# Full teacher period
python scripts/eof_01_download_rrs.py --sensor modisa --start 2012-05 --end 2016-04
python scripts/eof_02_train_validate.py --train 2012-05 2015-04 --test 2015-05 2016-04

# Track B (OLCI correction and homogeneity)
python scripts/02_train.py
python scripts/03_apply.py
python scripts/04_homogeneity.py
```

All settings are in [`config/config.yaml`](config/config.yaml) (`eof_pft` section
for Track A). Scripts accept `--config` and `--pfts` (e.g. `--pfts GREEN PICO`).

Tests run on synthetic fields:

```bash
pytest
```

## Structure

```
config/config.yaml           settings
scripts/eof_01–03            Track A: download NASA Rrs; train + validate; predict + compare across 2016
scripts/01–04                CMEMS download; Track B train, apply, homogeneity
src/goc_pft/eof.py           spectral standardization, EOF, stepwise AIC regression
src/goc_pft/pilot.py         EOF-PFT model, model factory, CV, learning curve, EOF stability, transfer
src/goc_pft/dnn.py           multi-output residual network with uncertainty (deep ensemble)
src/goc_pft/rrs.py           NASA L3m reading and stacking
src/goc_pft/                 io, masks, features, model, validation, homogeneity
tests/                       synthetic tests, including end-to-end runs
```

## Known limitations

- Track A inherits the merged product's own errors: the result is consistent
  with Copernicus, not necessarily closer to in situ truth.
- The teacher period includes the 2014–2016 warm anomaly in the Gulf.
- NASA reports degraded MODIS-Aqua ocean-colour accuracy from mid-2021 onward
  because of orbit drift; use VIIRS for the later years.
- VIIRS-SNPP has five visible Rrs bands versus nine used for MODIS-Aqua.
- In Xi et al. (2020), skill is low for prokaryotes and Prochlorococcus and
  moderate for green algae; expect the teacher to be weakest there.
- PFT algorithms target open-ocean (Case 1) waters; keep shallow and coastal
  Case 2 pixels masked.

## References

- Xi, H., Bretagnon, M., Mehdipour, E., Demaria, J., Mangin, A., & Bracher, A. (2025).
  Consistent long-term observations of surface phytoplankton functional types from space.
  *State of the Planet*, 6-osr9, 7. https://sp.copernicus.org/articles/6-osr9/7/2025/
- Xi, H., Losa, S. N., Mangin, A., Soppa, M. A., Garnesson, P., Demaria, J., Liu, Y.,
  d'Andon, O. H. F., & Bracher, A. (2020). Global retrieval of phytoplankton functional
  types based on empirical orthogonal functions using CMEMS GlobColour merged products
  and further extension to OLCI data. *Remote Sensing of Environment*, 240, 111704.
  https://doi.org/10.1016/j.rse.2020.111704
- Copernicus Marine Service: OCEANCOLOUR_GLO_BGC_L4_MY_009_104.
  https://data.marine.copernicus.eu/product/OCEANCOLOUR_GLO_BGC_L4_MY_009_104
- NASA OB.DAAC: MODIS-Aqua and VIIRS-SNPP L3m RRS, R2022.0.
  https://www.earthdata.nasa.gov/data/catalog/ob-cloud-modisa-l3m-rrs-2022.0
