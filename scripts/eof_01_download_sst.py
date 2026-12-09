"""Download NASA L3m monthly 4 km daytime SST (same sensor as the Rrs) and stack it for the study region.

The SST is an optional DNN input (eof_pft.dnn.use_sst). Global files are
downloaded to <raw>/nasa/<sensor>_sst/, subset to the region and combined into
eof_pft.sensors.<sensor>.sst_file.

Example: python scripts/eof_01_download_sst.py --sensor modisa --start 2013-01 --end 2018-12
"""

import argparse
import shutil

import earthaccess
import pandas as pd

from goc_pft.config import load_config
from goc_pft.covariates import stack_sst
from goc_pft.io import write_netcdf


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default=None, help="Key under eof_pft.sensors (default: eof_pft.sensor)")
    ap.add_argument("--start", default=None, help="YYYY-MM (default: pilot train year)")
    ap.add_argument("--end", default=None, help="YYYY-MM (default: pilot test year)")
    ap.add_argument("--keep-global", action="store_true", help="Keep the global files")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ecfg = cfg["eof_pft"]
    sensor = args.sensor or ecfg["sensor"]
    sc = ecfg["sensors"][sensor]
    if "sst_short_name" not in sc:
        raise SystemExit(f"No sst_short_name for sensor {sensor} in the config.")
    start = pd.Timestamp(args.start or f"{ecfg['pilot']['train_year']}-01")
    end = pd.Timestamp(args.end or f"{ecfg['pilot']['test_year']}-12") + pd.offsets.MonthEnd(0)

    earthaccess.login()
    granules = earthaccess.search_data(
        short_name=sc["sst_short_name"],
        temporal=(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")),
        granule_name=sc["sst_granule_pattern"],
    )
    print(f"{sensor} SST: {len(granules)} granules for {start:%Y-%m} to {end:%Y-%m}")
    if not granules:
        raise SystemExit("No granules found: check sst_short_name / sst_granule_pattern in the config.")

    tmp = cfg["paths"]["raw"] / "nasa" / f"{sensor}_sst"
    tmp.mkdir(parents=True, exist_ok=True)
    files = earthaccess.download(granules, local_path=str(tmp))

    ds = stack_sst(files, cfg["region"], sc.get("sst_var", "sst"))
    ds.attrs.update({"sensor": sensor, "source": sc["sst_short_name"]})
    write_netcdf(ds, sc["sst_file"])
    print(f"Wrote {sc['sst_file']} {dict(ds.sizes)}")
    if not args.keep_global:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
