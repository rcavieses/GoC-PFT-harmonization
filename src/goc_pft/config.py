"""Configuration loading."""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "config" / "config.yaml"


def load_config(path: str | Path | None = None) -> dict:
    """Read the YAML config and resolve relative paths against the repo root."""
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    def resolve(value):
        p = Path(value)
        return p if p.is_absolute() else REPO_ROOT / p

    for key, value in cfg.get("paths", {}).items():
        cfg["paths"][key] = resolve(value)
    for sensor in cfg.get("eof_pft", {}).get("sensors", {}).values():
        sensor["file"] = resolve(sensor["file"])
        if "sst_file" in sensor:
            sensor["sst_file"] = resolve(sensor["sst_file"])
    return cfg
