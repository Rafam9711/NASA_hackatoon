#!/usr/bin/env python3
"""Extrae las columnas de características del modelo entrenado y las guarda en JSON."""

from __future__ import annotations

import json
from pathlib import Path

import joblib

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "nuevo_leon_randomforest_classifier.pkl"
OUTPUT_PATH = MODELS_DIR / "nuevo_leon_feature_columns.json"


def obtener_columnas(model) -> list[str]:
    # Intenta usar directamente el pipeline
    if hasattr(model, "feature_names_in_"):
        return list(model.feature_names_in_)

    # Intenta extraer del primer paso (imputer, scaler, etc.)
    if hasattr(model, "named_steps"):
        for step_name in model.named_steps:
            step = model.named_steps[step_name]
            if hasattr(step, "feature_names_in_"):
                return list(step.feature_names_in_)

    raise RuntimeError(
        "No fue posible obtener la lista de columnas desde el modelo. "
        "Ejecuta nuevamente el notebook de entrenamiento para regenerar el modelo."
    )


def main() -> None:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró el modelo en {MODEL_PATH}. Entrena antes de exportar las columnas."
        )

    model = joblib.load(MODEL_PATH)
    columnas = obtener_columnas(model)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(columnas, indent=2), encoding="utf-8")
    print(f"Se guardaron {len(columnas)} columnas en {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
