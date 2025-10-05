"""Configuración de logging compartida."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from forecast365 import config
from forecast365.utils.io import ensure_output_dir


def setup_logging() -> logging.Logger:
    ensure_output_dir()
    logger = logging.getLogger("forecast365")
    logger.setLevel(logging.INFO)

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    file_handler = RotatingFileHandler(config.OUTPUT_LOG, maxBytes=1_000_000, backupCount=3)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
