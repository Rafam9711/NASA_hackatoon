"""Configuraciones globales para el proyecto de pronóstico 365 días."""

from pathlib import Path
import os

# Directorios base
BASE_DIR = Path(__file__).resolve().parent
CACHE_DIR = BASE_DIR / "cache"
OUTPUT_DIR = BASE_DIR / "output"
DATA_DIR = Path("/mnt/data")  # donde residen los CSV históricos


def _resolve_data_path(filename: str) -> Path:
    candidates = [
        DATA_DIR / filename,
        BASE_DIR.parent / "data" / filename,
        Path.cwd() / "data" / filename,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


# Archivos históricos
NASA_HIST_PATH = _resolve_data_path("nasa_power_nuevo_leon_daily_2000-01-01_2025-12-31.csv")
OPEN_METEO_HIST_PATH = _resolve_data_path("open_meteo_nuevo_leon_daily_2000-01-01_2025-10-05.csv")

# Modelo entrenado
MODEL_PATH = BASE_DIR / "nuevo_leon_randomforest_classifier.pkl"

# Salidas requeridas
OUTPUT_CSV = OUTPUT_DIR / "pronostico_lluvia_365d.csv"
OUTPUT_LINE_PLOT = OUTPUT_DIR / "pronostico_linea.png"
OUTPUT_CALENDAR_PLOT = OUTPUT_DIR / "calendario_heatmap.png"
OUTPUT_LOG = OUTPUT_DIR / "run.log"

# Configuración API
ACCU_API_KEY = os.getenv("ACCUWEATHER_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")

# Constantes generales
DEFAULT_LOCATION_KEY = "2425606"  # Monterrey, MX (puede sobrescribirse por CLI)
DEFAULT_LAT = 25.6866
DEFAULT_LON = -100.3161

# Ventanas de lag utilizadas en el modelo original
LAG_WINDOWS = {
    "lag_days": [1],
    "rolling_windows": [3, 7],
}

# Horizonte máximo en días
MAX_HORIZON = 730

# Segmentos de confianza
CONFIDENCE_SEGMENTS = {
    "alta": range(0, 17),
    "media": range(17, 46),
    "baja": range(46, MAX_HORIZON + 1),
}

# Nombres de columnas clave
PRECIP_NASA_COL = "PRECTOTCORR"
PRECIP_OPEN_METEO_COL = "om_precipitation_sum"
RAIN_OPEN_METEO_COL = "om_rain_sum"

# Placeholder para radiación derivada (cuando no exista)"""
