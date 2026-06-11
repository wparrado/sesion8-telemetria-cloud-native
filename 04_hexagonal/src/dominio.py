"""
Arquitectura Hexagonal — Capa de Dominio
Núcleo puro: sin imports de FastAPI, SQLAlchemy, ni nada externo.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Protocol
import uuid


# ── Entidades y Valor Objects ──────────────────────────────────────────────────

@dataclass(frozen=True)
class Dinero:
    monto: float
    moneda: str = "USD"

    def __add__(self, otro: "Dinero") -> "Dinero":
        assert self.moneda == otro.moneda
        return Dinero(self.monto + otro.monto, self.moneda)

    def __str__(self):
        return f"{self.moneda} {self.monto:.2f}"


@dataclass
class LineaPedido:
    producto_id: str
    cantidad: int
    precio_unitario: Dinero

    @property
    def subtotal(self) -> Dinero:
        return Dinero(self.precio_unitario.monto * self.cantidad, self.precio_unitario.moneda)


@dataclass
class Pedido:
    cliente_id: str
    lineas: List[LineaPedido] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    confirmado: bool = False

    @property
    def total(self) -> Dinero:
        moneda = self.lineas[0].precio_unitario.moneda if self.lineas else "USD"
        return sum((l.subtotal for l in self.lineas), Dinero(0.0, moneda))

    def agregar_linea(self, linea: LineaPedido):
        if self.confirmado:
            raise ValueError("No se puede modificar un pedido confirmado")
        self.lineas.append(linea)

    def confirmar(self):
        if not self.lineas:
            raise ValueError("No se puede confirmar un pedido vacío")
        self.confirmado = True


# ── Ports (interfaces abstractas) ─────────────────────────────────────────────

class PedidoRepositorio(Protocol):
    """Puerto de salida: la BD implementará esto."""
    def guardar(self, pedido: Pedido) -> None: ...
    def buscar_por_id(self, id: str) -> Pedido | None: ...


class NotificacionService(Protocol):
    """Puerto de salida: Email/SMS/Push implementará esto."""
    def notificar_confirmacion(self, pedido: Pedido) -> None: ...


# ── Caso de Uso (Application Service) ─────────────────────────────────────────

class ConfirmarPedidoUseCase:
    """
    Orquesta el caso de uso sin conocer la BD ni el canal de notificación.
    Solo depende de interfaces (Ports), no de implementaciones.
    """
    def __init__(self, repo: PedidoRepositorio, notificaciones: NotificacionService):
        self._repo = repo
        self._notif = notificaciones

    def ejecutar(self, pedido_id: str) -> Pedido:
        pedido = self._repo.buscar_por_id(pedido_id)
        if not pedido:
            raise ValueError(f"Pedido {pedido_id} no encontrado")
        pedido.confirmar()
        self._repo.guardar(pedido)
        self._notif.notificar_confirmacion(pedido)
        return pedido
