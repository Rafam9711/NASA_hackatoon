@echo off
title NASA Hackatoon - Iniciador Principal
color 0a
echo.
echo  ███╗   ██╗ █████╗ ███████╗ █████╗     ██╗  ██╗ █████╗  ██████╗██╗  ██╗ █████╗ ████████╗ ██████╗  ██████╗ ███╗   ██╗
echo  ████╗  ██║██╔══██╗██╔════╝██╔══██╗    ██║  ██║██╔══██╗██╔════╝██║ ██╔╝██╔══██╗╚══██╔══╝██╔═══██╗██╔═══██╗████╗  ██║
echo  ██╔██╗ ██║███████║███████╗███████║    ███████║███████║██║     █████╔╝ ███████║   ██║   ██║   ██║██║   ██║██╔██╗ ██║
echo  ██║╚██╗██║██╔══██║╚════██║██╔══██║    ██╔══██║██╔══██║██║     ██╔═██╗ ██╔══██║   ██║   ██║   ██║██║   ██║██║╚██╗██║
echo  ██║ ╚████║██║  ██║███████║██║  ██║    ██║  ██║██║  ██║╚██████╗██║  ██╗██║  ██║   ██║   ╚██████╔╝╚██████╔╝██║ ╚████║
echo  ╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝    ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝    ╚═════╝  ╚═════╝ ╚═╝  ╚═══╝
echo.
echo                                    🌧️ Predictor de Lluvia con IA 🌧️
echo.
echo ==================================================================================
echo 🚀 INICIANDO PROYECTO COMPLETO...
echo ==================================================================================
echo.
echo ✅ APIs configuradas:
echo    - AccuWeather API: (define ACCUWEATHER_API_KEY en tu .env)
echo    - Google Maps API: (define GOOGLE_MAPS_API_KEY en tu .env)
echo.
echo 📋 Para usar la aplicación necesitas 2 terminales:
echo.
echo    🐍 TERMINAL 1 - Backend Flask (Puerto 5000)
echo    ⚡ TERMINAL 2 - Frontend Next.js (Puerto 3000)  
echo.
echo ==================================================================================
echo.

:MENU
echo Selecciona una opción:
echo.
echo   1. 🐍 Iniciar Backend Flask (Terminal 1)
echo   2. ⚡ Iniciar Frontend Next.js (Terminal 2)  
echo   3. 🚀 Abrir AMBAS terminales automáticamente
echo   4. 🌐 Abrir aplicación en navegador
echo   5. 📖 Ver instrucciones de uso
echo   6. ❌ Salir
echo.
set /p choice=Ingresa tu opción (1-6): 

if "%choice%"=="1" goto BACKEND
if "%choice%"=="2" goto FRONTEND
if "%choice%"=="3" goto BOTH
if "%choice%"=="4" goto BROWSER
if "%choice%"=="5" goto INSTRUCTIONS
if "%choice%"=="6" goto EXIT

echo ❌ Opción inválida. Intenta de nuevo.
goto MENU

:BACKEND
echo.
echo 🐍 Iniciando Backend Flask en nueva terminal...
start cmd /k "title Backend Flask && start_backend.bat"
echo ✅ Backend iniciado en nueva ventana
goto MENU

:FRONTEND  
echo.
echo ⚡ Iniciando Frontend Next.js en nueva terminal...
start cmd /k "title Frontend Next.js && start_frontend.bat"
echo ✅ Frontend iniciado en nueva ventana
goto MENU

:BOTH
echo.
echo 🚀 Iniciando AMBOS servidores...
echo.
echo Paso 1: Iniciando Backend Flask...
start cmd /k "title 🐍 Backend Flask - Puerto 5000 && start_backend.bat"
timeout /t 3 /nobreak > nul

echo Paso 2: Iniciando Frontend Next.js...  
start cmd /k "title ⚡ Frontend Next.js - Puerto 3000 && start_frontend.bat"
timeout /t 2 /nobreak > nul

echo.
echo ✅ ¡Ambos servidores iniciados!
echo 📋 Espera 10-15 segundos y luego ve a: http://localhost:3000
echo.
goto MENU

:BROWSER
echo.
echo 🌐 Abriendo aplicación en navegador...
start http://localhost:3000
echo ✅ Si no se abre automáticamente, ve a: http://localhost:3000
goto MENU

:INSTRUCTIONS
echo.
echo ==================================================================================
echo 📖 INSTRUCCIONES DE USO
echo ==================================================================================
echo.
echo 1. 🚀 Ejecuta opción 3 para iniciar ambos servidores
echo.
echo 2. 🌐 Ve a http://localhost:3000 en tu navegador
echo.
echo 3. 🏠 Verás la página de inicio con clima general
echo.
echo 4. 🎛️ Haz CLICK en "Personalizado" en el menú superior
echo.
echo 5. 🔧 En la sección personalizada podrás:
echo    - 📍 Seleccionar ubicación (Monterrey, CDMX, etc.)
echo    - 📅 Elegir año y período (30-365 días)
echo    - ⚙️ Ajustar umbral de lluvia (30%%, 50%%, 70%%)
echo    - 🤖 Generar predicción con modelo ML
echo.
echo 6. 🎯 Haz CLICK en "Generar Predicción"
echo.
echo 7. 📊 Verás:
echo    - Resumen estadístico
echo    - Calendario interactivo con colores
echo    - Detalles por día (click en cualquier día)
echo.
echo 8. 💾 Puedes exportar resultados en CSV
echo.
echo ⚠️ IMPORTANTE: Ambos servidores deben estar corriendo
echo.
pause
goto MENU

:EXIT
echo.
echo 👋 ¡Gracias por usar NASA Hackatoon!
echo 🌧️ Proyecto de predicción de lluvia con IA
echo.
pause
exit

pause