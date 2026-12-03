"""Download NASA L3m monthly 4 km Rrs (MODIS-Aqua or VIIRS-SNPP) and stack it for the study region.

Requires a NASA Earthdata account (earthaccess reads ~/.netrc or asks for
credentials). Global per-band files are downloaded to data/raw/nasa/<sensor>/,
subset to the region and combined into eof_pft.sensors.<sensor>.file.

Example (pilot): python scripts/eof_01_download_rrs.py --sensor modisa --start 2013-01 --end 2014-12
"""

import argparse
import shutil

import earthaccess
import pandas as pd

from goc_pft.config import load_config
from goc_pft.io import write_netcdf
from goc_pft.rrs import stack_monthly


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=None)
    ap.add_argument("--sensor", default=None, help="Key under eof_pft.sensors (default: eof_pft.sensor)")
    ap.add_argument("--start", default=None, help="YYYY-MM (default: pilot train year)")
    ap.add_argument("--end", default=None, help="YYYY-MM (default: pilot test year)")
    ap.add_argument("--keep-global", action="store_true", help="Keep the global per-band files")
    args = ap.parse_args()

    cfg = load_config(args.config)
    ecfg = cfg["eof_pft"]
    sensor = args.sensor or ecfg["sensor"]
    sc = ecfg["sensors"][sensor]
    start = pd.Timestamp(args.start or f"{ecfg['pilot']['train_year']}-01")
    end = pd.Timestamp(args.end or f"{ecfg['pilot']['test_year']}-12") + pd.offsets.MonthEnd(0)

    earthaccess.login()
    results = earthaccess.search_data(
        short_name=sc["short_name"],
        temporal=(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")),
        granule_name=sc["granule_pattern"],
    )
    wanted = [g for g in results if any(f".Rrs_{b}." in link for link in g.data_links() for b in sc["bands"])]
    print(f"{sensor}: {len(wanted)} granules ({len(sc['bands'])} bands) for {start:%Y-%m} to {end:%Y-%m}")
    if not wanted:
        raise SystemExit("No granules found: check short_name / granule_pattern in the config.")

    tmp = cfg["paths"]["raw"] / "nasa" / sensor
    tmp.mkdir(parents=True, exist_ok=True)
    files = earthaccess.download(wanted, local_path=str(tmp))

    ds = stack_monthly(files, cfg["region"], sc["bands"])
    ds.attrs.update({"sensor": sensor, "source": sc["short_name"]})
    write_netcdf(ds, sc["file"])
    print(f"Wrote {sc['file']} {dict(ds.sizes)}")
    if not args.keep_global:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
