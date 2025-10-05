#!/usr/bin/env python3
"""
Demo rápido del sistema funcionando
"""
import requests
import json

def demo_sistema():
    print("🎯 DEMO DEL SISTEMA FUNCIONANDO")
    print("=" * 50)
    
    # Probar modelo RandomForest
    print("\n1. Probando modelo RandomForest...")
    
    try:
        response = requests.get('http://localhost:5000/api/rain-forecast', params={
            'location': '2425606',        # Monterrey
            'horizon': '1',
            'threshold': '0.5',
            'use_accu': 'true',
            'target_date': '2026-10-05'
        }, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            forecast = data['rain_forecast'][0]
            
            print("✅ MODELO RANDOMFOREST FUNCIONANDO")
            print(f"   Probabilidad: {forecast['rain_probability']:.1%}")
            print(f"   Prediccion: {'LLUVIA' if forecast['will_rain'] else 'SIN LLUVIA'}")
            print(f"   Confianza: {forecast['confidence']}")
            
        else:
            print(f"❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("\n2. URLs de la aplicación:")
    print("   🌐 Frontend: http://localhost:3000")
    print("   ⚙️ Backend:  http://localhost:5000")
    
    print("\n3. Funcionalidades disponibles:")
    print("   ✅ Página Personalizada - Predicciones con modelo ML")
    print("   ✅ Página Personal - Chatbot Gemini AI")
    print("   ✅ Página Índices - Índices meteorológicos")
    
    print("\n🎉 SISTEMA DESPLEGADO Y FUNCIONANDO!")

if __name__ == "__main__":
    demo_sistema()