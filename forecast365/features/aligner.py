"""Alineación de columnas para asegurar compatibilidad con el modelo entrenado."""

from __future__ import annotations

import logging
from typing import Dict, Iterable

import numpy as np
import pandas as pd

LOGGER = logging.getLogger(__name__)


def align_columns(
    df: pd.DataFrame,
    feature_list: Iterable[str],
    fillna_strategy: str = "median",
) -> pd.DataFrame:
    """Ordena y rellena columnas conforme al esquema entrenado."""

    aligned = df.copy()
    for column in feature_list:
        if column not in aligned.columns:
            LOGGER.debug("Se crea columna faltante: %s", column)
            aligned[column] = np.nan

    aligned = aligned[list(feature_list)]

    if fillna_strategy == "median":
        aligned = aligned.fillna(aligned.median(numeric_only=True))
    elif fillna_strategy == "zero":
        aligned = aligned.fillna(0)
    else:
        aligned = aligned.fillna(method="ffill").fillna(method="bfill")

    return aligned
