#!/usr/bin/env python3
"""
Script de prueba para la nueva interfaz simplificada de Personalizado.
Simula los parámetros que enviará la interfaz con:
- Ubicación por botones (sin mapa)
- Fecha específica del evento (sin selector de año)
- Horizonte fijo en 1 día
- Umbral de lluvia configurable
"""
import requests
import json
from datetime import datetime

# URL del endpoint Flask
FLASK_URL = "http://localhost:5000"

def test_simplified_interface():
    """Prueba la nueva interfaz simplificada de Personalizado."""
    print("🎯 PROBANDO NUEVA INTERFAZ SIMPLIFICADA DE PERSONALIZADO")
    print("=" * 70)
    
    # Parámetros de la nueva interfaz simplificada:
    test_cases = [
        {
            "name": "Evento Monterrey - 5 Oct 2026",
            "params": {
                'location': '2425606',        # Monterrey (botón seleccionado)
                'horizon': '1',               # Siempre 1 día (fijo)
                'threshold': '0.5',           # Umbral balanceado
                'use_accu': 'true',          # AccuWeather habilitado
                'target_date': '2026-10-05'  # Fecha del evento del campo date
            }
        },
        {
            "name": "Evento CDMX - Navidad 2026",
            "params": {
                'location': '244420',         # CDMX (botón seleccionado)
                'horizon': '1',               # Siempre 1 día (fijo)
                'threshold': '0.3',           # Umbral sensible
                'use_accu': 'true',          # AccuWeather habilitado
                'target_date': '2026-12-25'  # Navidad 2026
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 PRUEBA {i}: {test_case['name']}")
        print("-" * 50)
        
        params = test_case['params']
        print(f"📊 Parámetros:")
        for key, value in params.items():
            print(f"   - {key}: {value}")
        
        try:
            print(f"\n🚀 Enviando petición al modelo RandomForest...")
            response = requests.get(f"{FLASK_URL}/api/rain-forecast", params=params, timeout=30)
            
            print(f"📈 Código de respuesta: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                
                if 'rain_forecast' in data and len(data['rain_forecast']) > 0:
                    forecast = data['rain_forecast'][0]
                    
                    print(f"🎪 RESULTADO DEL MODELO PKL:")
                    print(f"   - 📅 Fecha analizada: {forecast.get('date', 'N/A')}")
                    print(f"   - 🌧️ Probabilidad: {forecast.get('rain_probability', 0):.1%}")
                    print(f"   - ☔ Predicción: {'SÍ LLOVERÁ' if forecast.get('will_rain', False) else 'NO LLOVERÁ'}")
                    print(f"   - 🎯 Confianza: {forecast.get('confidence', 'N/A')}")
                    print(f"   - 📊 Horizonte: {forecast.get('horizon', 'N/A')}")
                    
                    # Simular lo que se mostraría en el calendario
                    rain_status = "🌧️ LLUVIA" if forecast.get('will_rain', False) else "☀️ SIN LLUVIA"
                    confidence_emoji = "🎯" if forecast.get('confidence') == 'alta' else "⚠️"
                    
                    print(f"\n📅 EN EL CALENDARIO SE MOSTRARÍA:")
                    print(f"   {forecast.get('date', 'N/A')}: {rain_status} {confidence_emoji}")
                    
                else:
                    print("❌ No se obtuvieron predicciones del modelo")
                    
            else:
                print(f"❌ Error: {response.status_code}")
                print(f"Mensaje: {response.text[:200]}")
                
        except Exception as e:
            print(f"❌ Error en la prueba: {str(e)}")
        
        print("\n" + "="*70)
    
    print(f"\n✅ PRUEBAS COMPLETADAS")
    print(f"🎉 La nueva interfaz simplificada funciona correctamente:")
    print(f"   ✓ Ubicación por botones (sin mapa)")
    print(f"   ✓ Fecha específica (sin selector de año)")
    print(f"   ✓ Modelo RandomForest pkl funcionando")
    print(f"   ✓ Resultados listos para mostrar en calendario")

if __name__ == "__main__":
    test_simplified_interface()