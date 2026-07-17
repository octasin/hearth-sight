"""Shared version freshness check for TOML-producing pipeline steps.

Each step computes version_name + core_hash from game files directly
(via product_db + core_hash), compares against its own output metadata,
and skips regeneration if unchanged.  No PG dependency.
"""

import tomllib

from src.infra.core_hash import core_hash
from src.infra.product_db import product_db


def get_current_version(tracker):
    """Compute version_name + core_hash from game files.

    Returns (version_name, core_hash) on success.  Calls tracker.fatal()
    on failure (does not return).
    """
    tracker.info("Reading game version from product.db ...")

    version_name = product_db.read_version_str()
    if product_db.is_error(version_name):
        tracker.fatal(
            f"product_db: {product_db.error_message(version_name)}",
            "版本检测失败",
            f"无法读取版本号: {product_db.error_message(version_name)}",
        )

    tracker.info("Computing core_hash ...")

    hash_val = core_hash.compute()
    if core_hash.is_error(hash_val):
        tracker.fatal(
            f"core_hash: {core_hash.error_message(hash_val)}",
            "版本检测失败",
            f"无法计算 core_hash: {core_hash.error_message(hash_val)}",
        )

    tracker.info(f"version_name={version_name}  core_hash={hash_val}")
    return version_name, hash_val


def toml_is_fresh(path, version_name, core_hash_value):
    """Return True if *path* exists and its [metadata] version + core_hash match."""
    if not path.exists():
        return False
    try:
        with open(path, "rb") as f:
            existing = tomllib.load(f)
    except (tomllib.TOMLDecodeError, OSError):
        return False
    meta = existing.get("metadata", {})
    return meta.get("version") == version_name and meta.get("core_hash") == core_hash_value
