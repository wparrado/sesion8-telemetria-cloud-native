"""
DEMO CLASE: FaaS — Función serverless (simulada localmente)
Equivalente a una Azure Function / AWS Lambda / Google Cloud Function.

Muestra:
  - Pago por uso (se activa solo cuando hay evento)
  - Cold Start: primera invocación es más lenta
  - Escalado a cero: no hay réplica corriendo si no hay demanda

Ejecutar: python faas_demo.py
"""
import time
import random
import json

# Simula estado frío/caliente de la función
_warm = False
_cold_start_ms = 800   # ms de penalización en primera invocación


def handler(evento: dict, contexto: dict) -> dict:
    """
    Punto de entrada de la función serverless.
    En producción: decorada con @app.function_name() en Azure Functions
    o exportada como handler en AWS Lambda.
    """
    global _warm

    inicio = time.time()

    # Simular Cold Start si la función estaba inactiva
    if not _warm:
        print(f"  [COLD START] Inicializando función... ({_cold_start_ms}ms)")
        time.sleep(_cold_start_ms / 1000)
        _warm = True

    # Lógica de negocio
    pedido_id = evento.get("pedido_id")
    monto     = evento.get("monto", 0)

    # Simular procesamiento
    time.sleep(random.uniform(0.01, 0.05))

    latencia_total = (time.time() - inicio) * 1000
    resultado = {
        "pedido_id": pedido_id,
        "factura_generada": True,
        "latencia_ms": round(latencia_total, 1),
        "cold_start": not _warm or latencia_total > 200,
    }
    print(f"  [FUNCIÓN] Procesado pedido {pedido_id} en {latencia_total:.0f}ms")
    return resultado


# ── Simulador local de invocaciones ──────────────────────────────────────────

def calcular_costo_faas(invocaciones: int, duracion_avg_ms: float,
                         memoria_mb: int = 256) -> float:
    """Fórmula aproximada AWS Lambda: $0.0000166667 por GB-segundo."""
    gb = memoria_mb / 1024
    segundos = duracion_avg_ms / 1000
    precio_por_invocacion = 0.0000002       # $0.20 por millón de invocaciones
    precio_por_gb_s = 0.0000166667
    return (invocaciones * precio_por_invocacion) + (invocaciones * gb * segundos * precio_por_gb_s)


if __name__ == "__main__":
    print("=" * 55)
    print("DEMO FaaS — Simulación de invocaciones serverless")
    print("=" * 55)

    pedidos = [{"pedido_id": f"PED-{i:04d}", "monto": random.uniform(50, 5000)} for i in range(5)]

    for i, pedido in enumerate(pedidos):
        print(f"\nInvocación #{i+1}")
        ctx = {"function_name": "facturacion-fn", "memory_mb": 256}
        resultado = handler(pedido, ctx)
        print(f"  Resultado: {json.dumps(resultado, indent=2)}")
        # Simular inactividad entre invocaciones
        if i == 2:
            print("\n  [PAUSA 5s — función se enfría...]\n")
            _warm = False  # type: ignore
            time.sleep(1)  # acortado para demo

    print("\n" + "=" * 55)
    print("ANÁLISIS DE COSTO FaaS vs Contenedor Permanente")
    print("=" * 55)
    invs = 1_000_000
    costo_faas = calcular_costo_faas(invs, duracion_avg_ms=150, memoria_mb=256)
    costo_ec2  = 0.0166 * 24 * 30   # t3.micro us-east-1
    print(f"  FaaS  (1M invocaciones/mes, 150ms avg): ${costo_faas:.2f}")
    print(f"  EC2   (t3.micro, siempre encendido):    ${costo_ec2:.2f}")
    print(f"  Ahorro FaaS si tráfico es esporádico:   ${max(0, costo_ec2-costo_faas):.2f}")
    print("\n  ¡El Cold Start es el precio del escalado a cero!")
