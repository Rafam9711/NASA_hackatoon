# 🌦️ NASA Rain Forecasting Toolkit - Configuración Completa

Este proyecto ahora tiene una **arquitectura completa separada** con:
- **Backend Flask**: API para datos dinámicos de AccuWeather
- **Frontend Next.js**: Aplicación web moderna con datos en tiempo real
- **Modelo ML**: Pronósticos de lluvia con Random Forest

## 🚀 Inicio Rápido

### 1. Configurar API Keys

Crea un archivo `.env` en la raíz del proyecto:

```bash
# API Keys - Obtén las tuyas en:
# AccuWeather: https://developer.accuweather.com/
# Google Maps: https://console.cloud.google.com/
ACCUWEATHER_API_KEY=tu_api_key_aqui
GOOGLE_MAPS_API_KEY=tu_api_key_aqui

# Configuración del backend
FLASK_BACKEND_URL=http://localhost:5000
```

### 2. Instalar Dependencias

```bash
# Dependencias de Python (backend + ML)
pip install -r requirements.txt
pip install flask flask-cors python-dotenv

# Dependencias de Node.js (frontend)
cd orbital_weather_web
npm install
cd ..
```

### 3. Ejecutar los Servidores

**Terminal 1 - Backend Flask:**
```bash
python "C:\Users\emili\OneDrive\Desktop\NASA_hack\NASA_hackatoon\flask_backend\test_app.py"
```

**Terminal 2 - Frontend Next.js:**
```bash
cd "C:\Users\emili\OneDrive\Desktop\NASA_hack\NASA_hackatoon\orbital_weather_web"
npm run dev
```

### 4. Acceder a la Aplicación

- 🌐 **Frontend**: http://localhost:3000
- 🔧 **API Backend**: http://localhost:5000
- 📊 **Streamlit (opcional)**: `streamlit run apps/streamlit_nuevo_leon.py`

## 📡 API Endpoints Disponibles

### Backend Flask (Puerto 5000)

- `GET /health` - Estado del servidor
- `GET /api/test` - Endpoint de prueba
- `GET /api/current-weather?location=2425606` - Clima actual
- `GET /api/forecast?location=2425606&days=5` - Pronóstico 5 días
- `GET /api/rain-forecast?location=2425606&horizon=30` - Pronóstico ML lluvia
- `GET /api/config` - Configuración del sistema

### Frontend Next.js (Puerto 3000)

- `GET /api/current` - Proxy al clima actual
- `GET /api/forecast` - Proxy al pronóstico
- `GET /api/weather` - Proxy al pronóstico ML

## 🔄 Flujo de Datos

```
AccuWeather API → Flask Backend → Next.js Frontend → Usuario
                      ↓
                Modelo ML (Random Forest) → Predicciones de Lluvia
```

## 🛠️ Estructura del Proyecto

```
NASA_hackatoon/
├── flask_backend/          # 🐍 Servidor Flask
│   ├── app.py             # API principal completa
│   ├── test_app.py        # API de prueba simple
│   └── run.py             # Script de inicio
├── orbital_weather_web/    # ⚡ Aplicación Next.js
│   ├── app/
│   │   ├── api/          # Endpoints del frontend
│   │   └── page.js       # Página principal con datos dinámicos
│   └── package.json
├── forecast365/           # 🤖 Modelo ML y pipeline
├── apps/                  # 📊 Aplicación Streamlit
├── data/                  # 📈 Datos históricos
└── models/               # 🧠 Modelos entrenados
```

## ✨ Características Implementadas

### Backend Flask
- ✅ API RESTful con CORS habilitado
- ✅ Integración con AccuWeather en tiempo real
- ✅ Pronósticos ML usando Random Forest
- ✅ Manejo de errores y fallbacks
- ✅ Configuración flexible con variables de entorno

### Frontend Next.js
- ✅ Interfaz moderna con datos dinámicos
- ✅ Indicadores de carga y manejo de errores
- ✅ Consumo de múltiples APIs
- ✅ Responsive design
- ✅ Actualización automática de datos

### Integración
- ✅ Comunicación en tiempo real entre backend y frontend
- ✅ Datos meteorológicos actuales desde AccuWeather
- ✅ Pronósticos combinados (API + ML)
- ✅ Configuración de CORS para desarrollo local

## 🔧 Solución de Problemas

### Backend no responde
```bash
# Verificar que Flask está ejecutándose
curl http://localhost:5000/health

# Si no responde, reiniciar:
python flask_backend/test_app.py
```

### Frontend no puede conectar al backend
```bash
# Verificar archivo .env.local en orbital_weather_web/
echo "FLASK_BACKEND_URL=http://localhost:5000" > orbital_weather_web/.env.local

# Reiniciar Next.js
cd orbital_weather_web
npm run dev
```

### Sin API key de AccuWeather
- El sistema funciona sin API key pero con funcionalidad limitada
- Obtén una API key gratuita en: https://developer.accuweather.com/

## 🎯 Próximos Pasos

1. **Producción**: Configurar con servidores de producción (Gunicorn + Nginx)
2. **Base de Datos**: Agregar Redis/PostgreSQL para cacheo
3. **Autenticación**: Implementar sistema de usuarios
4. **Monitoreo**: Agregar logging y métricas
5. **Testing**: Implementar tests unitarios y de integración

---

## 📝 Notas de Desarrollo

- Los datos se obtienen dinámicamente de AccuWeather
- El modelo ML se ejecuta en el backend
- El frontend consume las APIs via fetch
- CORS está configurado para desarrollo local
- Los archivos .env manejan la configuración sensible