"""Download monthly 4 km GlobColour PFTs (merged and OLCI) for the study region.

Requires a Copernicus Marine account; run `copernicusmarine login` once first.
"""

import argparse

import copernicusmarine

from goc_pft.config import load_config


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=None)
    args = ap.parse_args()
    cfg = load_config(args.config)
    r, c, paths = cfg["region"], cfg["cmems"], cfg["paths"]

    jobs = [
        (c["merged_dataset"], c["merged_start"], paths["merged_file"]),
        (c["olci_dataset"], c["olci_start"], paths["olci_file"]),
    ]
    for dataset_id, start, out in jobs:
        print(f"Downloading {dataset_id} -> {out}")
        copernicusmarine.subset(
            dataset_id=dataset_id,
            variables=cfg["pft"]["variables"],
            minimum_longitude=r["lon_min"],
            maximum_longitude=r["lon_max"],
            minimum_latitude=r["lat_min"],
            maximum_latitude=r["lat_max"],
            start_datetime=start,
            end_datetime=c["end"],
            output_directory=str(out.parent),
            output_filename=out.name,
        )


if __name__ == "__main__":
    main()
