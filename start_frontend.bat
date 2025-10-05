@echo off
title NASA Hackatoon - Frontend Next.js
echo 🌐 Iniciando NASA Hackatoon - Frontend Next.js...

REM Verificar que estamos en el directorio correcto
if not exist "orbital_weather_web\package.json" (
    echo ❌ Error: No se encuentra orbital_weather_web\package.json
    echo Asegurate de ejecutar este script desde la raiz del proyecto
    pause
    exit /b 1
)

REM Verificar Node.js
node --version > nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Node.js no está instalado
    echo Instala Node.js desde https://nodejs.org/
    pause
    exit /b 1
) else (
    echo ✅ Node.js disponible
)

REM Cambiar al directorio del frontend
cd orbital_weather_web

REM Instalar dependencias si es necesario
if not exist "node_modules" (
    echo 📦 Instalando dependencias de Next.js...
    npm install
)

REM Configurar variables de entorno
if not exist ".env.local" (
    echo FLASK_BACKEND_URL=http://localhost:5000 > .env.local
    echo ✅ Archivo .env.local creado
) else (
    echo ✅ Archivo .env.local encontrado
)

echo.
echo 🚀 Iniciando Next.js en http://localhost:3000
echo 🔗 Conectando con Flask backend en http://localhost:5000
echo 🎛️ Sección "Personalizado" disponible con modelo ML
echo.
echo ✅ Funcionalidades disponibles:
echo    - Clima actual y pronóstico
echo    - Predictor ML personalizable
echo    - Calendario interactivo
echo    - Exportación de datos
echo.
echo 🚨 IMPORTANTE: 
echo 1. Asegurate de que el backend Flask esté corriendo primero
echo 2. Ve a http://localhost:3000 en tu navegador
echo 3. Click en "Personalizado" para usar el modelo ML
echo.
echo Presiona Ctrl+C para detener el servidor
echo.

npm run dev

pause