# Forecast365 – Pronóstico binario de lluvia para Nuevo León

Este proyecto genera un pronóstico "¿Lloverá sí/no?" para los próximos 365 días en Nuevo León utilizando un modelo `RandomForestClassifier` previamente entrenado y guardado en `nuevo_leon_randomforest_classifier.pkl`.

## Características

- Consume datos históricos de NASA POWER y Open-Meteo para construir lags y climatología.
- Integra AccuWeather (si proporcionas `ACCUWEATHER_API_KEY` y `locationKey`) para los primeros 45 días.
- Usa Open-Meteo (16 días) y climatología mensual como fallback automático.
- Genera un CSV con probabilidades, etiquetas binarias, horizonte y etiqueta de confianza.
- Produce gráficos (línea y heatmap calendario) y un log de ejecución.

## Instalación

1. Crea un entorno virtual y activa:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Instala dependencias:
   ```bash
   pip install -r requirements.txt
   ```
3. (Opcional) Exporta claves de API:
   ```bash
   export ACCUWEATHER_API_KEY="<tu_api_key>"
   export GOOGLE_MAPS_API_KEY="<tu_api_key_google>"
   ```

Asegúrate de colocar los CSV históricos en `/mnt/data/` y el modelo en la raíz del proyecto (`forecast365/nuevo_leon_randomforest_classifier.pkl`).

## Uso

```bash
python pipeline.py --accu true --location 2425606 --horizon 365 --threshold 0.5 --anomaly 1.0
```

Argumentos:
- `--accu`: `true/false`. Usa AccuWeather si hay API key.
- `--location`: location key de AccuWeather (por defecto Monterrey).
- `--horizon`: número de días (máx 365).
- `--threshold`: umbral para clasificar lluvia (default 0.5).
- `--anomaly`: factor multiplicador para ajustar la climatología (>1 aumenta la probabilidad).

## Salidas

- `output/pronostico_lluvia_365d.csv`
- `output/pronostico_linea.png`
- `output/calendario_heatmap.png`
- `output/run.log`

## Extensiones futuras

- Integrar modelos estacionales (ECMWF/CFS) para horizontes >45 días.
- Incorporar pronósticos horarios adicionales o correcciones bias.

## Licencia

Uso interno.
