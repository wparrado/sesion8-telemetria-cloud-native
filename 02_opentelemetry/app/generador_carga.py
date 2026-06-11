"""
Generador de carga para demo en clase.
Simula tráfico real para ver las 3 señales en Grafana/Jaeger.

Ejecutar (en otra terminal):
  python generador_carga.py
"""
import time
import random
import requests

PRODUCTOS = ["laptop-pro", "mouse-inalambrico", "teclado-mecanico", "monitor-4k"]
URL = "http://localhost:8081/pedidos"

print("Generando carga... Ctrl+C para detener")
print("Ver trazas en:   http://localhost:16686  (Jaeger)")
print("Ver métricas en: http://localhost:3000   (Grafana)")
print("Ver métricas en: http://localhost:9090   (Prometheus)")

while True:
    producto = random.choice(PRODUCTOS)
    cantidad = random.randint(1, 5)
    try:
        r = requests.post(f"{URL}/{producto}", params={"cantidad": cantidad}, timeout=2)
        status = r.status_code
        print(f"  → POST /pedidos/{producto} [{status}]")
    except Exception as e:
        print(f"  ✗ Error: {e}")
    time.sleep(random.uniform(0.2, 1.0))
