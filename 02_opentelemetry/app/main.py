"""
DEMO CLASE: OpenTelemetry - Las 3 señales en acción
Muestra métricas, trazas y logs estructurados (JSON) desde un solo servicio.

Ejecutar:
  pip install fastapi uvicorn opentelemetry-sdk opentelemetry-exporter-otlp-proto-grpc \
              opentelemetry-instrumentation-fastapi opentelemetry-instrumentation-logging \
              python-json-logger
  python main.py
"""

import os
import time
import random
import logging
import json
from fastapi import FastAPI, HTTPException

OTEL_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "localhost:4317")
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.sdk.resources import Resource, SERVICE_NAME

_resource = Resource.create({SERVICE_NAME: "tienda-service"})

# ── Configuración de Trazas ──────────────────────────────────────────────────
tracer_provider = TracerProvider(resource=_resource)
tracer_provider.add_span_processor(
    BatchSpanProcessor(OTLPSpanExporter(endpoint=OTEL_ENDPOINT, insecure=True))
)
trace.set_tracer_provider(tracer_provider)
tracer = trace.get_tracer("tienda-service")

# ── Configuración de Métricas ────────────────────────────────────────────────
reader = PeriodicExportingMetricReader(
    OTLPMetricExporter(endpoint=OTEL_ENDPOINT, insecure=True),
    export_interval_millis=5000,
)
meter_provider = MeterProvider(metric_readers=[reader], resource=_resource)
metrics.set_meter_provider(meter_provider)
meter = metrics.get_meter("tienda-service")

# Instrumentos de métricas
pedidos_counter    = meter.create_counter("pedidos_total", description="Total de pedidos procesados")
latencia_histogram = meter.create_histogram("pedido_latencia_ms", description="Latencia de procesamiento en ms")

# ── Logs estructurados (JSON) ─────────────────────────────────────────────────
# LoggingInstrumentor inyecta trace_id y span_id automáticamente en cada LogRecord.
# pythonjsonlogger serializa cada campo como clave JSON independiente —
# Loki/ELK pueden indexar y filtrar por campo sin parsear texto.
LoggingInstrumentor().instrument(set_logging_format=False)

class _JsonFormatter(logging.Formatter):
    """Serializa el LogRecord a una línea JSON. Cada campo es indexable."""
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp":  self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level":      record.levelname,
            "service":    "tienda-service",
            "logger":     record.name,
            # OTel inyecta estos campos en el record vía LoggingInstrumentor:
            "trace_id":   getattr(record, "otelTraceID", ""),
            "span_id":    getattr(record, "otelSpanID", ""),
            "event":      record.getMessage(),
        }
        # Merge de campos extra pasados con logger.info("...", extra={...})
        for key, val in record.__dict__.items():
            if key not in ("msg", "args", "levelname", "name", "created",
                           "filename", "lineno", "funcName", "otelTraceID",
                           "otelSpanID", "otelServiceName", "exc_info",
                           "exc_text", "stack_info", "msecs", "relativeCreated",
                           "thread", "threadName", "processName", "process",
                           "pathname", "module", "message"):
                payload[key] = val
        return json.dumps(payload, ensure_ascii=False)

handler = logging.StreamHandler()
handler.setFormatter(_JsonFormatter())
logging.root.handlers = [handler]
logging.root.setLevel(logging.INFO)
logger = logging.getLogger("tienda-service")

app = FastAPI(title="Tienda Service — Demo Observabilidad")
FastAPIInstrumentor.instrument_app(app)


@app.post("/pedidos/{producto_id}")
async def crear_pedido(producto_id: str, cantidad: int = 1):
    """
    DEMO: cada llamada genera las 3 señales de observabilidad:
      - Traza   → un span con atributos de negocio
      - Métrica → incrementa contador y registra latencia
      - Log     → registro estructurado con trace_id correlacionado
    """
    inicio = time.time()

    with tracer.start_as_current_span("crear_pedido") as span:
        span.set_attribute("producto.id", producto_id)
        span.set_attribute("pedido.cantidad", cantidad)
        span.set_attribute("usuario.region", "LATAM")

        # Simular trabajo y fallo ocasional (10%)
        time.sleep(random.uniform(0.05, 0.3))
        if random.random() < 0.1:
            span.set_attribute("error", True)
            # Cada campo es una clave JSON separada — Loki puede filtrar por producto_id
            logger.error("stock_insuficiente", extra={
                "producto_id": producto_id,
                "error_code":  "STOCK_001",
            })
            raise HTTPException(status_code=409, detail="Stock insuficiente")

        latencia_ms = (time.time() - inicio) * 1000

        pedidos_counter.add(1, {"producto": producto_id, "status": "ok"})
        latencia_histogram.record(latencia_ms, {"operacion": "crear_pedido"})

        # Log estructurado: cada campo es indexable, trace_id inyectado por OTel
        # Output: {"timestamp":"...","level":"INFO","trace_id":"abc123","producto_id":"laptop","cantidad":2,...}
        logger.info("pedido_creado", extra={
            "producto_id": producto_id,
            "cantidad":    cantidad,
            "latencia_ms": round(latencia_ms, 1),
            "region":      "LATAM",
        })

        return {"pedido_id": f"PED-{int(time.time())}", "producto": producto_id,
                "cantidad": cantidad, "latencia_ms": round(latencia_ms, 1)}


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8081)
