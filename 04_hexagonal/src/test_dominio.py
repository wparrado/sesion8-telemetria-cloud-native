"""
Tests unitarios del dominio hexagonal.
No necesitan BD, red ni framework — el dominio es puro.
Ejecutar: pytest test_dominio.py -v
"""
import pytest
from dominio import Pedido, LineaPedido, Dinero, ConfirmarPedidoUseCase


# ── Fixtures ──────────────────────────────────────────────────────────────────

def linea(producto="laptop", cantidad=2, precio=1000.0):
    return LineaPedido(producto, cantidad, Dinero(precio))


class RepoFalso:
    def __init__(self, pedido=None):
        self._pedido = pedido
        self.guardado = None

    def guardar(self, p): self.guardado = p
    def buscar_por_id(self, _): return self._pedido


class NotifFalsa:
    def __init__(self): self.enviada = False
    def notificar_confirmacion(self, _): self.enviada = True


# ── Tests de Entidad ──────────────────────────────────────────────────────────

def test_total_calcula_correctamente():
    pedido = Pedido("cliente-1")
    pedido.agregar_linea(linea("laptop", 2, 1000.0))
    pedido.agregar_linea(linea("mouse", 3, 25.0))
    assert pedido.total == Dinero(2075.0)


def test_no_se_puede_agregar_linea_a_pedido_confirmado():
    pedido = Pedido("cliente-1")
    pedido.agregar_linea(linea())
    pedido.confirmar()
    with pytest.raises(ValueError, match="confirmado"):
        pedido.agregar_linea(linea("extra"))


def test_no_se_puede_confirmar_pedido_vacio():
    pedido = Pedido("cliente-1")
    with pytest.raises(ValueError, match="vacío"):
        pedido.confirmar()


# ── Tests de Caso de Uso ──────────────────────────────────────────────────────

def test_confirmar_pedido_llama_repo_y_notificacion():
    pedido = Pedido("cliente-1")
    pedido.agregar_linea(linea())

    repo = RepoFalso(pedido=pedido)
    notif = NotifFalsa()
    uc = ConfirmarPedidoUseCase(repo, notif)

    resultado = uc.ejecutar(pedido.id)

    assert resultado.confirmado is True
    assert repo.guardado is not None
    assert notif.enviada is True


def test_confirmar_pedido_inexistente_lanza_error():
    repo = RepoFalso(pedido=None)
    notif = NotifFalsa()
    uc = ConfirmarPedidoUseCase(repo, notif)

    with pytest.raises(ValueError, match="no encontrado"):
        uc.ejecutar("id-inexistente")
