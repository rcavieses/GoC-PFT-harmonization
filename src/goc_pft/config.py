"""Configuration loading.

`config.yaml` (in git) holds relative paths and all method settings. A sibling
`config.local.yaml` (not in git) holds machine-specific values such as absolute
data paths; when present it is deep-merged over the main file: nested mappings
are merged key by key, any other value (scalar or list) replaces the original.
"""

from __future__ import annotations

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "config" / "config.yaml"
LOCAL_NAME = "config.local.yaml"


def deep_merge(base: dict, override: dict) -> dict:
    """New dict with `override` merged into `base` (recursively for nested dicts)."""
    out = dict(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def local_config_path(path: str | Path | None = None) -> Path:
    """The local override file that goes with a config file: same folder, `config.local.yaml`."""
    return (Path(path) if path else DEFAULT_CONFIG).resolve().parent / LOCAL_NAME


def load_config(path: str | Path | None = None, local: bool = True) -> dict:
    """Read the YAML config, merge config.local.yaml over it and resolve relative paths."""
    path = Path(path) if path else DEFAULT_CONFIG
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    lpath = local_config_path(path)
    if local and lpath.exists() and lpath.resolve() != path.resolve():
        with open(lpath, encoding="utf-8") as fh:
            cfg = deep_merge(cfg, yaml.safe_load(fh) or {})

    def resolve(value):
        p = Path(value)
        return p if p.is_absolute() else REPO_ROOT / p

    for key, value in cfg.get("paths", {}).items():
        cfg["paths"][key] = resolve(value)
    for sensor in cfg.get("eof_pft", {}).get("sensors", {}).values():
        sensor["file"] = resolve(sensor["file"])
        if "sst_file" in sensor:
            sensor["sst_file"] = resolve(sensor["sst_file"])
    region = cfg.get("region", {})
    if region.get("polygon_file"):
        region["polygon_file"] = resolve(region["polygon_file"])
    dom = cfg.get("domains", {})
    for key in ("gulf_polygon", "manuscript_polygon"):
        if dom.get(key):
            dom[key] = resolve(dom[key])
    return cfg
