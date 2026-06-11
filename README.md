# Sesión 8 — Telemetría, Código Limpio y Cloud-Native

Ejemplos ejecutables para la Sesión 8 de la Certificación de Monolitos y Microservicios.

## Requisitos previos

- [Docker](https://docs.docker.com/get-docker/) + [Colima](https://github.com/abiosoft/colima) (o Docker Desktop)
- [uv](https://docs.astral.sh/uv/) — gestor de paquetes Python
- Python 3.11+
- `kubectl` + KEDA instalado (solo para el ejemplo 05)

## Estructura

```
.
├── 01_observabilidad/docker/   Stack de observabilidad (Prometheus, Grafana, Jaeger, OTel Collector)
├── 02_opentelemetry/app/       App FastAPI con las 3 señales: trazas, métricas y logs
├── 03_antipatrones/            Before/after de los 3 antipatrones de microservicios
├── 04_hexagonal/src/           Arquitectura Hexagonal con tests de dominio puro
├── 05_keda_faas/               Demo de escalado con KEDA y comparativa FaaS vs VM
└── GUIA.md                     Comandos detallados y buenas prácticas por tema
```

## Inicio rápido

```bash
# Terminal 1 — Infra: Prometheus, Grafana, Jaeger, OTel Collector
cd 01_observabilidad/docker
docker compose up -d

# Terminal 2 — App instrumentada con OpenTelemetry
cd 02_opentelemetry/app
uv sync
uv run python main.py

# Terminal 3 — Generador de tráfico
cd 02_opentelemetry/app
uv run python generador_carga.py
```

## Ejemplos

### 01 — Stack de Observabilidad

Levanta los 4 componentes de observabilidad con un solo comando.

| Herramienta | URL | Credenciales |
|-------------|-----|--------------|
| Grafana | http://localhost:3000 | admin / admin123 |
| Prometheus | http://localhost:9090 | — |
| Jaeger | http://localhost:16686 | — |

### 02 — App con OpenTelemetry

API REST de pedidos que emite trazas a Jaeger, métricas a Prometheus y logs estructurados en JSON con `trace_id` correlacionado.

```bash
cd 02_opentelemetry/app && uv sync && uv run python main.py
# → http://localhost:8081/docs
```

Queries PromQL para explorar:
```promql
pedidos_total
rate(pedidos_total[2m])
histogram_quantile(0.99, rate(pedido_latencia_ms_bucket[2m]))
```

### 03 — Antipatrones de Diseño

Código `before/after` de los 3 antipatrones más comunes en microservicios:
- Monolito Distribuido
- Shared Library con Lógica de Negocio
- Servicio CRUD Anémico

```
03_antipatrones/
├── before/monolito_distribuido.py
├── before/servicio_crud_anemico.py
└── after/pedidos_correcto.py
```

### 04 — Arquitectura Hexagonal

Implementación completa con Domain Core puro, Ports como interfaces y Adaptadores de entrada (FastAPI) y salida (in-memory). Los tests del dominio corren sin BD, sin red y sin Docker.

```bash
cd 04_hexagonal/src && uv sync
uv run pytest test_dominio.py -v   # tests en < 1 segundo
uv run python adaptadores.py       # API en :8082
# → http://localhost:8082/docs
```

### 05 — KEDA y FaaS

Demo local de escalado basado en métricas de negocio y comparativa de costo FaaS vs VM.

```bash
cd 05_keda_faas
uv run python faas_demo.py
```

## Documentación

Ver [GUIA.md](GUIA.md) para comandos completos, buenas prácticas por tema y métricas DORA de referencia.
