"""Funciones de IO y utilidades de archivos."""

from __future__ import annotations

from pathlib import Path

from forecast365 import config


def ensure_cache_dir() -> None:
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)


def ensure_output_dir() -> None:
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
