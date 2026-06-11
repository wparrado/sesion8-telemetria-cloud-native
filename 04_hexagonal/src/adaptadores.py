"""
Arquitectura Hexagonal — Adaptadores (infraestructura)
Los adaptadores implementan los Ports. El dominio no los conoce.
"""
from __future__ import annotations
from typing import Dict
from dominio import Pedido, PedidoRepositorio, NotificacionService


# ── Adaptador de Persistencia (In-Memory para demo) ───────────────────────────

class PedidoRepositorioMemoria:
    """Implementación de PedidoRepositorio. En producción: PostgreSQL, DynamoDB."""
    def __init__(self):
        self._store: Dict[str, Pedido] = {}

    def guardar(self, pedido: Pedido) -> None:
        self._store[pedido.id] = pedido
        print(f"[REPO] Pedido {pedido.id} persistido. Total: {pedido.total}")

    def buscar_por_id(self, id: str) -> Pedido | None:
        return self._store.get(id)


# ── Adaptador de Notificaciones (consola para demo) ───────────────────────────

class NotificacionConsola:
    """Implementación de NotificacionService. En producción: SendGrid, SNS."""
    def notificar_confirmacion(self, pedido: Pedido) -> None:
        print(f"[EMAIL] Cliente {pedido.cliente_id}: pedido {pedido.id} confirmado. Total: {pedido.total}")


# ── Adaptador de Entrada: API REST (FastAPI) ──────────────────────────────────

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dominio import LineaPedido, Dinero, ConfirmarPedidoUseCase

# Composición de dependencias (en producción: contenedor DI)
repo    = PedidoRepositorioMemoria()
notif   = NotificacionConsola()
use_case = ConfirmarPedidoUseCase(repo=repo, notificaciones=notif)

app = FastAPI(title="Pedidos Service — Arquitectura Hexagonal")


class LineaRequest(BaseModel):
    producto_id: str
    cantidad: int
    precio: float


@app.post("/pedidos", status_code=201)
def crear_pedido(cliente_id: str, lineas: list[LineaRequest]):
    pedido = Pedido(cliente_id=cliente_id)
    for l in lineas:
        pedido.agregar_linea(LineaPedido(l.producto_id, l.cantidad, Dinero(l.precio)))
    repo.guardar(pedido)
    return {"pedido_id": pedido.id, "total": str(pedido.total)}


@app.post("/pedidos/{pedido_id}/confirmar")
def confirmar_pedido(pedido_id: str):
    try:
        pedido = use_case.ejecutar(pedido_id)
        return {"pedido_id": pedido.id, "confirmado": pedido.confirmado, "total": str(pedido.total)}
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Punto de entrada ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8082)
