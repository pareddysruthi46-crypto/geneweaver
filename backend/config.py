"""Load and validate GeneWeaver application configuration."""

import json
import math
from dataclasses import fields
from pathlib import Path

from backend.schemas import AppConfig


def validate_config(config):
    """Validate application configuration values."""

    if not isinstance(config.app_name, str) or not config.app_name.strip():
        raise ValueError("app_name must be a non-empty string.")

    if not isinstance(config.version, str) or not config.version.strip():
        raise ValueError("version must be a non-empty string.")

    if not isinstance(config.debug, bool):
        raise ValueError("debug must be a boolean.")

    if (
        isinstance(config.max_sequence_length, bool)
        or not isinstance(config.max_sequence_length, int)
        or config.max_sequence_length <= 0
    ):
        raise ValueError("max_sequence_length must be a positive integer.")

    if config.default_algorithm not in {"global", "local"}:
        raise ValueError("default_algorithm must be 'global' or 'local'.")

    for name in ("match_score", "mismatch_score", "minimum_score"):
        value = getattr(config, name)
        if value is None and name == "minimum_score":
            continue
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError(f"{name} must be a finite number.")

    return config


def load_config(config_path=None):
    """Load JSON configuration, falling back to application defaults."""

    if config_path is None:
        return validate_config(AppConfig())

    path = Path(config_path)

    try:
        with path.open("r", encoding="utf-8") as config_file:
            data = json.load(config_file)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"Configuration file not found: {path}"
        ) from None
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON configuration: {exc.msg} "
            f"(line {exc.lineno}, column {exc.colno})."
        ) from exc

    if not isinstance(data, dict):
        raise ValueError("Configuration must be a JSON object.")

    allowed_keys = {item.name for item in fields(AppConfig)}
    unknown_keys = set(data) - allowed_keys
    if unknown_keys:
        names = ", ".join(sorted(unknown_keys))
        raise ValueError(f"Unknown configuration setting(s): {names}")

    try:
        config = AppConfig(**data)
    except TypeError as exc:
        raise ValueError(f"Invalid configuration: {exc}") from exc

    return validate_config(config)
