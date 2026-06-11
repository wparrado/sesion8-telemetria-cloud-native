"""
ANTIPATRÓN ✗: Monolito Distribuido
-----------------------------------
Tres "microservicios" que se llaman síncronamente en cadena.
Un fallo en inventario tumba toda la operación.
El despliegue de uno obliga a validar los otros dos.
"""
import requests
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Servicio Pedidos — ANTIPATRÓN: Monolito Distribuido")

# ──────────────────────────────────────────────────────────────
# PROBLEMA: cadena síncrona rígida entre tres servicios
# Si inventario tarda 2s → el usuario espera 2s mínimo.
# Si inventario cae → los pedidos fallan al 100%.
# ──────────────────────────────────────────────────────────────

INVENTARIO_URL  = "http://inventario-service/stock"
FACTURACION_URL = "http://facturacion-service/factura"
NOTIF_URL       = "http://notificaciones-service/enviar"


@app.post("/pedidos")
def crear_pedido(producto_id: str, cantidad: int):
    # Llamada 1 → Inventario (síncrona, bloqueante)
    stock = requests.get(f"{INVENTARIO_URL}/{producto_id}", timeout=5)
    if stock.status_code != 200 or stock.json()["disponible"] < cantidad:
        raise HTTPException(503, "Inventario no disponible")

    # Llamada 2 → Facturación (síncrona, bloqueante)
    factura = requests.post(FACTURACION_URL, json={"producto": producto_id, "qty": cantidad}, timeout=5)
    if factura.status_code != 200:
        raise HTTPException(503, "Facturación no disponible")

    # Llamada 3 → Notificaciones (síncrona, bloqueante)
    requests.post(NOTIF_URL, json={"msg": "Pedido creado"}, timeout=5)

    # Si notificaciones está caído ↑, el pedido falla aunque ya fue facturado.
    # Inconsistencia de datos garantizada en producción.
    return {"status": "ok", "factura": factura.json()}
