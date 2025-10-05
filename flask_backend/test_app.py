"""
Servidor Flask simple para probar la configuración.
"""

from flask import Flask, jsonify
from flask_cors import CORS
import os
import sys
from pathlib import Path

app = Flask(__name__)
CORS(app)

@app.route('/health', methods=['GET'])
def health_check():
    """Endpoint de salud simple."""
    return jsonify({
        "status": "ok", 
        "message": "Flask backend funcionando correctamente",
        "python_path": sys.path[0]
    })

@app.route('/api/test', methods=['GET'])
def test_endpoint():
    """Endpoint de prueba."""
    return jsonify({
        "message": "API funcionando", 
        "working_directory": str(Path.cwd()),
        "flask_backend": "activo"
    })

if __name__ == '__main__':
    print("🚀 Iniciando servidor Flask de prueba...")
    print("🌐 Disponible en: http://localhost:5000")
    print("✅ Endpoints disponibles:")
    print("   - GET /health")
    print("   - GET /api/test")
    app.run(host='0.0.0.0', port=5000, debug=True)