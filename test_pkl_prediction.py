#!/usr/bin/env python3
"""
Script de prueba para validar que el modelo RandomForest pkl funcione correctamente
en la sección Personalizado.
"""
import requests
import json
from datetime import datetime, timedelta

# URL del endpoint Flask
FLASK_URL = "http://localhost:5000"

def test_rain_forecast_with_pkl():
    """Prueba la predicción usando el modelo RandomForest pkl."""
    print("🎯 PROBANDO PREDICCIÓN CON MODELO RANDOMFOREST PKL")
    print("=" * 60)
    
    # Parámetros para simular la petición desde "Personalizado"
    # Fecha de evento: 5 de octubre de 2026 (como en tu ejemplo)
    params = {
        'location': '2425606',  # Monterrey
        'horizon': '1',         # 1 día (óptimo para RandomForest)
        'threshold': '0.5',     # Umbral balanceado
        'use_accu': 'true',     # Usar AccuWeather
        'target_date': '2026-10-05'  # Fecha específica del evento
    }
    
    print(f"📊 Parámetros de prueba:")
    for key, value in params.items():
        print(f"   - {key}: {value}")
    
    try:
        print(f"\n🚀 Enviando petición a: {FLASK_URL}/api/rain-forecast")
        response = requests.get(f"{FLASK_URL}/api/rain-forecast", params=params, timeout=30)
        
        print(f"📈 Código de respuesta: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ RESPUESTA DEL MODELO PKL:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            # Analizar la respuesta
            if 'rain_forecast' in data and len(data['rain_forecast']) > 0:
                forecast = data['rain_forecast'][0]
                print(f"\n🎪 RESULTADO PARA EL EVENTO:")
                print(f"   - Fecha: {forecast.get('date', 'N/A')}")
                print(f"   - Probabilidad de lluvia: {forecast.get('rain_probability', 0):.2%}")
                print(f"   - Lloverá: {'SÍ' if forecast.get('will_rain', False) else 'NO'}")
                print(f"   - Confianza: {forecast.get('confidence', 'N/A')}")
                return True
            else:
                print("❌ No se obtuvieron predicciones del modelo")
                return False
        else:
            print(f"❌ Error en la respuesta: {response.status_code}")
            print(f"Mensaje: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error en la prueba: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_rain_forecast_with_pkl()
    if success:
        print(f"\n🎉 ¡Prueba exitosa! El modelo RandomForest pkl está funcionando correctamente.")
    else:
        print(f"\n💥 Prueba falló. Revisar configuración del modelo pkl.")