# 🎮 GUÍA DE DEMOSTRACIÓN - NASA Hackatón Weather App

## 🚀 ESTADO ACTUAL
- ✅ **Flask Backend**: Corriendo en http://localhost:5000
- ✅ **Next.js Frontend**: Corriendo en http://localhost:3000
- ✅ **Todas las APIs**: Funcionando correctamente
- ✅ **Enfoque**: Nuevo León, México

---

## 🎯 DEMOSTRACIÓN PASO A PASO

### **PASO 1: Abrir la Aplicación** 
```
🌐 URL: http://localhost:3000
```
**Qué verás:**
- Logo de ClimaWeb
- Navegación: INICIO | PERSONALIZADO | ÍNDICES
- Video de fondo con overlay meteorológico

---

### **PASO 2: Sección INICIO (AccuWeather)**
**Qué hace:** Muestra datos meteorológicos en tiempo real de AccuWeather para Nuevo León

**Funcionalidades:**
- 🌡️ **Temperatura actual** con sensación térmica
- 🌤️ **Condiciones actuales** (nublado, soleado, etc.)
- 📅 **Pronóstico 5 días** con temperaturas máx/mín
- 💨 **Detalles completos**: humedad, viento, presión, UV
- 📊 **Pronóstico por horas** para el día actual

**Para probar:**
1. La página debería cargar automáticamente los datos
2. Si ves "No se pudieron cargar datos", refresca la página
3. Verifica que muestre "Nuevo León, México"

---

### **PASO 3: Sección PERSONALIZADO (Predicciones ML)** 
**Qué hace:** Genera predicciones de lluvia usando el modelo Random Forest entrenado específicamente para Nuevo León

**Para probar:**
1. 🖱️ **Click en "PERSONALIZADO"** en la navegación superior
2. 📍 **Ubicación**: Ya configurado para Monterrey, NL (2425606)
3. ⚙️ **Configurar parámetros**:
   - **Año**: 2025 (ya seleccionado)
   - **Horizonte**: 365 días (recomendado)
   - **Umbral**: 50% (balanceado)
   - **AccuWeather**: ✓ activado
4. 🔮 **Click "Generar Predicción"**
5. ⏳ **Esperar 10-30 segundos** (modelo procesando)

**Qué deberías ver:**
- 📊 Resumen estadístico de probabilidades
- 📅 Calendario interactivo con colores:
  - 🟢 Verde: Baja probabilidad de lluvia
  - 🟡 Amarillo: Probabilidad moderada  
  - 🔴 Rojo: Alta probabilidad de lluvia
- 🖱️ **Click en cualquier día** para ver detalles específicos
- 💾 **Botón "Exportar CSV"** para descargar resultados

---

### **PASO 4: Sección ÍNDICES (NUEVO)** 
**Qué hace:** Calcula 6 índices meteorológicos en tiempo real basados en condiciones actuales

**Para probar:**
1. 🖱️ **Click en "ÍNDICES"** en la navegación superior  
2. 📍 **Ubicación**: Monterrey, Nuevo León (ya seleccionado)
3. 📊 **Click "Cargar Índices"**
4. ⏳ **Esperar 3-5 segundos**

**Índices calculados:**
- 🏃‍♂️ **Confort Actividades Exteriores** (temperatura + humedad)
- 🌬️ **Calidad del Aire Estimada** (viento + visibilidad)  
- ☀️ **Índice UV** (radiación solar)
- 🏋️ **Ejercicio al Aire Libre** (múltiples factores)
- 💧 **Necesidad de Hidratación** (temperatura + humedad)
- 🧴 **Sequedad de Piel** (humedad + viento)

**Niveles de interpretación:**
- 🟢 **Excelente/Ideal**: Condiciones óptimas
- 🔵 **Bueno**: Condiciones favorables  
- 🟡 **Moderado/Regular**: Condiciones aceptables
- 🟠 **Alto/Pobre**: Precaución necesaria
- 🔴 **Muy Alto/Extremo**: Evitar actividad

---

## 🧪 PRUEBAS ESPECÍFICAS DEL MODELO ML

### **Verificando el Modelo Random Forest:**
El modelo fue entrenado específicamente con datos históricos de Nuevo León y puede predecir lluvia con diferentes horizontes temporales.

**Parámetros de prueba recomendados:**
- ✅ **Ubicación**: 2425606 (Monterrey, NL)
- ✅ **Horizonte**: 30 días (respuesta rápida) o 365 días (análisis completo)
- ✅ **Umbral**: 50% (balanceado entre sensibilidad y especificidad)
- ✅ **AccuWeather**: Activado (usa datos reales cuando disponibles)

**Qué verificar:**
1. **Tiempo de respuesta**: 10-30 segundos es normal
2. **Datos de salida**: JSON con fechas, probabilidades y niveles de confianza
3. **Visualización**: Calendario con códigos de colores correctos
4. **Interactividad**: Click en días individuales funciona
5. **Export**: Descarga CSV con datos completos

---

## 🔧 APIs DE PRUEBA DIRECTA

Si quieres probar las APIs directamente en el navegador:

### **Health Check:**
```
http://localhost:5000/health
```
Debería devolver: `{"status": "healthy", "timestamp": "..."}`

### **Clima Actual (AccuWeather):**
```  
http://localhost:5000/api/current-weather?location=2425606
```
Debería devolver datos de temperatura, humedad, viento, etc.

### **Predicción ML:**
```
http://localhost:5000/api/rain-forecast?location=2425606&horizon=30&threshold=0.5
```
Debería devolver array con predicciones de 30 días

### **Índices Meteorológicos:**
```
http://localhost:5000/api/weather-indices?location=2425606  
```
Debería devolver 6 índices calculados con valores y niveles

---

## ⚠️ TROUBLESHOOTING

### **Error "Service Unavailable":**
- Verificar que Flask esté corriendo en puerto 5000
- Revisar logs en terminal de Flask
- El modelo puede tardar en la primera ejecución

### **Error "No se pudieron cargar datos":**
- Refrescar la página (F5)
- Verificar conexión entre Next.js y Flask
- Los datos fallback deberían activarse automáticamente

### **APIs no responden:**
- Comprobar que ambos servidores estén activos
- Flask: puerto 5000
- Next.js: puerto 3000

---

## 🎯 PUNTOS DESTACADOS PARA LA DEMOSTRACIÓN

1. **📊 Integración completa**: AccuWeather + ML + Índices calculados
2. **🤖 Modelo específico**: Entrenado exclusivamente para Nuevo León
3. **🎨 UI profesional**: Diseño listo para presentación
4. **📱 Responsive**: Funciona en móvil y desktop
5. **🔄 Datos fallback**: Sistema robusto que siempre funciona
6. **📈 Visualización interactiva**: Calendario, gráficos, mapas
7. **💾 Exportación**: Descarga de resultados en CSV
8. **⚡ APIs REST**: Arquitectura escalable y profesional

---

## 🏆 RESULTADO FINAL

**✅ Aplicación 100% funcional para NASA Hackatón**
- Datos en tiempo real ✓
- Predicciones ML ✓  
- Índices meteorológicos ✓
- Interfaz profesional ✓
- Enfoque específico en Nuevo León ✓

**¡LISTA PARA IMPRESIONAR! 🚀🌟**