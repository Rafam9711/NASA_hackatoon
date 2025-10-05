# NASA Rain Forecasting Toolkit

Este repositorio reúne todo lo necesario para generar y servir un pronóstico binario de lluvia para Nuevo León (México) utilizando datos históricos de NASA POWER y Open-Meteo, un modelo `RandomForestClassifier` ya entrenado y una aplicación Streamlit para explorarlo.

## Estructura
- `forecast365/`: paquete Python con la canalización principal, utilidades de datos y el modelo entrenado.
- `apps/`: aplicaciones Streamlit (actualmente `streamlit_nuevo_leon.py`).
- `scripts/`: scripts auxiliares para reproducir el flujo (clasificación anual, exportar columnas del modelo, generar notebook).
- `notebooks/`: experimentos y análisis en Jupyter.
- `data/`: archivos históricos CSV/XLSX necesarios para el entrenamiento e inferencia.
- `models/`: artefactos del modelo (`nuevo_leon_randomforest_classifier.pkl`, columnas en JSON).
- `outputs/` y `forecast365/output/`: resultados generados (csv, gráficas, logs) al ejecutar la canalización.
- `weather_data_retriever/`: herramienta auxiliar para descargar datos metereológicos (se incluye para referencia).

## Requisitos
- Python 3.12 (o 3.10+)
- Dependencias: `pip install -r requirements.txt`
- Variables de entorno opcionales:
  - `ACCUWEATHER_API_KEY`: habilita el pronóstico de 45 días de AccuWeather.
  - `GOOGLE_MAPS_API_KEY`: clave para tiles de mapa en la app Streamlit (opcional).

Puedes colocar estas variables en `.env` en la raíz y se cargarán si sigues la configuración sugerida en tu shell.

## Uso rápido
1. Crear y activar entorno virtual
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Ejecutar la canalización principal
   ```bash
   python forecast365/pipeline.py --accu true --location 2425606 --horizon 365 --threshold 0.5 --anomaly 1.0
   ```
   Los resultados se guardan en `forecast365/output/`.
3. Lanzar la app Streamlit
   ```bash
   streamlit run apps/streamlit_nuevo_leon.py
   ```

## Datos y modelo
- Los CSV necesarios viven en `data/` y están listos para versionarse (todos < 1 MB).
- El modelo `models/nuevo_leon_randomforest_classifier.pkl` (~36 MB) está dentro del límite de GitHub (<100 MB).
- Si regeneras el modelo desde los notebooks o scripts, recuerda actualizar también `models/nuevo_leon_feature_columns.json` y volver a ejecutar los scripts de verificación.

## Scripts útiles
- `scripts/clasificar_anio.py --year 2024`: genera un CSV con predicciones diarias para el año indicado.
- `scripts/exportar_columnas_modelo.py`: vuelca las columnas esperadas por el modelo a JSON.
- `scripts/generar_notebook_nuevo_leon.py`: reconstruye el notebook de experimentación.

## Preparar el repositorio para GitHub
1. Inicializa el repositorio y valida el estado:
   ```bash
   git init
   git status
   ```
2. Añade todos los archivos que necesitas versionar (el `.gitignore` ya excluye cachés, entornos virtuales y logs):
   ```bash
   git add .
   git commit -m "Initial import"
   ```
3. Crea un repositorio vacío en GitHub y agrega el remoto:
   ```bash
   git remote add origin git@github.com:<usuario>/<repositorio>.git
   git push -u origin main
   ```

Antes de subir asegúrate de que `streamlit run apps/streamlit_nuevo_leon.py` y `python forecast365/pipeline.py` funcionan sin errores.

## Próximos pasos
- Automatizar descargas de datos con `weather_data_retriever/`.
- Añadir pruebas unitarias para los módulos críticos (`forecast365/features`, `forecast365/data_sources`).
- Configurar CI (GitHub Actions) para validar el pipeline y la app Streamlit en cada push.
