"""
ANTIPATRÓN ✗: Servicio CRUD Anémico
--------------------------------------
El microservicio es un proxy transparente a la tabla.
No hay lógica de dominio, no hay validación, no hay semántica.
Cualquier regla de negocio vive dispersa en los clientes.
"""
from fastapi import FastAPI
from pydantic import BaseModel
import sqlite3

app = FastAPI(title="Pedidos Service — ANTIPATRÓN: CRUD Anémico")


class PedidoRow(BaseModel):
    producto_id: str
    cantidad: int
    precio: float
    estado: str  # el cliente decide el estado → sin invariantes


# Operaciones que solo "pasan datos" sin ningún comportamiento de dominio
@app.post("/pedidos")
def create(p: PedidoRow):
    # Sin validar stock, sin calcular precio, sin publicar evento
    db().execute("INSERT INTO pedidos VALUES (?,?,?,?)",
                 (p.producto_id, p.cantidad, p.precio, p.estado))
    return {"ok": True}


@app.get("/pedidos/{id}")
def read(id: int):
    return db().execute("SELECT * FROM pedidos WHERE id=?", (id,)).fetchone()


@app.put("/pedidos/{id}")
def update(id: int, p: PedidoRow):
    # Sin validar transiciones de estado (ej: CANCELADO → ENTREGADO)
    db().execute("UPDATE pedidos SET estado=? WHERE id=?", (p.estado, id))
    return {"ok": True}


@app.delete("/pedidos/{id}")
def delete(id: int):
    # Sin verificar si el pedido ya fue despachado
    db().execute("DELETE FROM pedidos WHERE id=?", (id,))
    return {"ok": True}


def db():
    return sqlite3.connect(":memory:")
