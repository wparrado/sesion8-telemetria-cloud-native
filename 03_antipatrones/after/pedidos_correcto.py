"""
CORRECCIÓN ✓: Comunicación asíncrona + dominio rico
-----------------------------------------------------
Pedidos publica un evento en cola.
Inventario, Facturación y Notificaciones se suscriben y reaccionan.
Un fallo en notificaciones NO afecta la creación del pedido.
"""
import json
import uuid
from enum import Enum
from dataclasses import dataclass, field
from typing import List
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Pedidos Service — Corrección: Async + Dominio Rico")


# ── Dominio rico con invariantes ──────────────────────────────────────────────

class EstadoPedido(str, Enum):
    PENDIENTE   = "PENDIENTE"
    CONFIRMADO  = "CONFIRMADO"
    DESPACHADO  = "DESPACHADO"
    CANCELADO   = "CANCELADO"

TRANSICIONES_VALIDAS = {
    EstadoPedido.PENDIENTE:  [EstadoPedido.CONFIRMADO, EstadoPedido.CANCELADO],
    EstadoPedido.CONFIRMADO: [EstadoPedido.DESPACHADO, EstadoPedido.CANCELADO],
    EstadoPedido.DESPACHADO: [],           # estado final
    EstadoPedido.CANCELADO:  [],           # estado final
}


@dataclass
class Pedido:
    producto_id: str
    cantidad: int
    precio_unitario: float
    estado: EstadoPedido = EstadoPedido.PENDIENTE
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    eventos: List[dict] = field(default_factory=list)

    @property
    def total(self) -> float:
        return self.cantidad * self.precio_unitario

    def confirmar(self):
        self._transicionar(EstadoPedido.CONFIRMADO)
        # Emitir evento de dominio (publicado a la cola después de persistir)
        self.eventos.append({
            "tipo": "PedidoConfirmado",
            "pedido_id": self.id,
            "producto_id": self.producto_id,
            "total": self.total,
        })

    def cancelar(self):
        self._transicionar(EstadoPedido.CANCELADO)
        self.eventos.append({"tipo": "PedidoCancelado", "pedido_id": self.id})

    def _transicionar(self, nuevo: EstadoPedido):
        if nuevo not in TRANSICIONES_VALIDAS[self.estado]:
            raise ValueError(f"Transición inválida: {self.estado} → {nuevo}")
        self.estado = nuevo


# ── Bus de eventos (simulado) ─────────────────────────────────────────────────

class EventBus:
    """Simula publicación a RabbitMQ/Kafka. En producción: SDK del broker."""
    _log: List[dict] = []

    def publish(self, evento: dict):
        self._log.append(evento)
        print(f"[EVENT BUS] Publicado: {json.dumps(evento)}")
        # Inventario, Facturación y Notificaciones consumen de forma independiente.

bus = EventBus()


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.post("/pedidos", status_code=201)
def crear_pedido(producto_id: str, cantidad: int, precio_unitario: float):
    pedido = Pedido(producto_id=producto_id, cantidad=cantidad, precio_unitario=precio_unitario)
    pedido.confirmar()
    # Persistir primero → luego publicar (outbox pattern en producción)
    for evento in pedido.eventos:
        bus.publish(evento)
    return {"pedido_id": pedido.id, "total": pedido.total, "estado": pedido.estado}


@app.put("/pedidos/{pedido_id}/cancelar")
def cancelar_pedido(pedido_id: str):
    # En producción: cargar del repositorio
    pedido = Pedido("producto-demo", 1, 100.0)
    pedido.confirmar()  # estado ficticio para demo
    try:
        pedido.cancelar()
    except ValueError as e:
        raise HTTPException(409, str(e))
    for evento in pedido.eventos:
        bus.publish(evento)
    return {"estado": pedido.estado}
