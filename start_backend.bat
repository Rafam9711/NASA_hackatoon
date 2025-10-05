@echo off
title NASA Hackatoon - Backend Flask
echo 🚀 Iniciando NASA Hackatoon - Backend Flask...

REM Verificar que estamos en el directorio correcto
if not exist "flask_backend\app.py" (
    echo ❌ Error: No se encuentra flask_backend\app.py
    echo Asegurate de ejecutar este script desde la raiz del proyecto
    pause
    exit /b 1
)

REM Activar entorno virtual si existe
if exist ".venv\Scripts\activate.bat" (
    echo ✅ Activando entorno virtual...
    call .venv\Scripts\activate.bat
) else (
    echo ⚠️  No se encontro entorno virtual, usando Python global
)

REM Verificar archivo .env
if not exist ".env" (
    echo ⚠️  No se encontro archivo .env
    echo Copia .env.example a .env y configura tus API keys
    if exist ".env.example" (
        copy .env.example .env
        echo ✅ Archivo .env creado desde .env.example
    )
) else (
    echo ✅ Archivo .env encontrado con API keys
)

REM Instalar dependencias si es necesario
echo 📦 Verificando dependencias...
pip install flask flask-cors python-dotenv pandas numpy requests joblib matplotlib seaborn scikit-learn > nul 2>&1

REM Iniciar el backend Flask completo
echo 🌐 Iniciando servidor Flask en http://localhost:5000
echo 🔑 AccuWeather API configurada
echo ⚡ Modelo ML cargado
echo.
echo ✅ Endpoints disponibles:
echo    - GET /health
echo    - GET /api/current-weather
echo    - GET /api/forecast  
echo    - GET /api/rain-forecast
echo.
echo 🚨 IMPORTANTE: Mantén esta ventana abierta mientras usas la app
echo Presiona Ctrl+C para detener el servidor
echo.

python flask_backend\app.py

pause