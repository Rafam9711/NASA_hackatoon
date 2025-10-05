@echo off
echo 🚀 Iniciando proyecto NASA Hackatoon...

REM Verificar Node.js
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js no está disponible
    echo Instala Node.js desde https://nodejs.org/
    pause
    exit /b 1
)

REM Configurar variables de entorno
set FLASK_BACKEND_URL=http://localhost:5000

REM Cambiar al directorio del frontend
cd /d "C:\Users\emili\OneDrive\Desktop\NASA_hack\NASA_hackatoon\orbital_weather_web"

REM Verificar que existe package.json
if not exist package.json (
    echo ❌ No se encuentra package.json en %CD%
    pause
    exit /b 1
)

REM Instalar dependencias si no existen
if not exist node_modules (
    echo 📦 Instalando dependencias...
    npm install
)

REM Crear archivo .env.local si no existe
if not exist .env.local (
    echo FLASK_BACKEND_URL=http://localhost:5000 > .env.local
)

echo ✅ Configuración completa
echo 🌐 Iniciando Next.js en http://localhost:3000
echo ⚠️  Asegúrate de que el backend Flask esté ejecutándose en http://localhost:5000
echo.

npm run dev