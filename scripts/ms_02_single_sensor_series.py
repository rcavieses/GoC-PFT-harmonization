"""Single-sensor PFT series for the manuscript re-analysis with GlobColour 202611 (step 3 of that task).

Series = unweighted spatial mean in mg m-3 (manuscript convention) of the predictions of the models trained
with GlobColour L3 as teacher (2012-05..2015-04; the old L3 and L3 202611 are identical before 2016-05, so
the teacher is the same for both versions), over:
  poligono                 manuscript polygon (13,928 px)
  poligono_prof50_dist10   manuscript mask depth >= 50 m and >= 10 km from the coast (10,033 px)
Sources: MODIS-Aqua 2002-08..2025-12, VIIRS-SNPP 2012-05..2025-12, and the splice used in the manuscript
re-analysis: MODIS up to 2021-12 and VIIRS from 2022-01 (MODIS drifts from 2022).

Output: long CSV (mes, mascara, sensor, modelo, pft, valor_mg_m3, product_version).

Usage:
  python scripts/ms_02_single_sensor_series.py --pred-modis <predict_modisa_...nc> --pred-viirs <predict_viirsn_...nc>
      --ms-masks <..._masks.nc> --out <file.csv>
"""

import argparse
from pathlib import Path

import pandas as pd
import xarray as xr

from goc_pft.config import load_config
from goc_pft.io import open_pft
from goc_pft.masks import domain_masks

PFTS = ["DIATO", "DINO", "GREEN", "HAPTO", "PROKAR", "PROCHLO", "MICRO", "NANO", "PICO"]


def lin_mean(da):
    s = da.mean(("lat", "lon")).to_series()
    s.index = pd.to_datetime(s.index).to_period("M").to_timestamp()
    return s


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--pred-modis", required=True)
    ap.add_argument("--pred-viirs", required=True)
    ap.add_argument("--ms-masks", required=True)
    ap.add_argument("--models", nargs="+", default=["dnn", "glm_sst"])
    ap.add_argument("--splice", default="2022-01")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = load_config(a.config)
    L4 = open_pft(cfg["paths"]["merged_file"], cfg["pft"]["variables"], cfg["region"])
    poly = domain_masks(L4, cfg["domains"], cfg["pft"]["variables"])["poligono_manuscrito"]
    K = xr.open_dataset(a.ms_masks).reindex(lat=L4.lat, lon=L4.lon, method="nearest", tolerance=1e-3)
    masks = {"poligono": poly, "poligono_prof50_dist10": K["m_d_prof_ge50m_y_dist_ge10km"].fillna(0).astype(bool)}
    preds = {"MODIS": xr.open_dataset(a.pred_modis), "VIIRS": xr.open_dataset(a.pred_viirs)}
    rows = []
    for mname, m in masks.items():
        for k in a.models:
            for p in PFTS:
                s = {sen: lin_mean(ds[f"{p}_{k}"].where(m)) for sen, ds in preds.items()}
                cut = pd.Timestamp(a.splice)
                s["MODIS_hasta2021_VIIRS_desde2022"] = pd.concat([s["MODIS"][s["MODIS"].index < cut],
                                                                  s["VIIRS"][s["VIIRS"].index >= cut]])
                for sen, x in s.items():
                    rows.append(pd.DataFrame({"mes": x.index, "mascara": mname, "sensor": sen, "modelo": k,
                                              "pft": p, "valor_mg_m3": x.values}))
    T = pd.concat(rows, ignore_index=True)
    T["product_version"] = "modelo de un solo sensor, maestro GlobColour L3 2012-05..2015-04 (idéntico en 202611)"
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    T.to_csv(a.out, index=False)
    print(a.out, T.groupby(["mascara", "sensor", "modelo"]).mes.agg(["min", "max", "count"]).to_string())


if __name__ == "__main__":
    main()
