# Sesión 8 — Guía de Ejemplos
## Telemetría, Código Limpio y Cloud-Native

---

## Ejemplos por tema

| Tema | Directorio |
|------|------------|
| Observabilidad + Prometheus + Grafana | `01_observabilidad/docker/` |
| OpenTelemetry (app + generador de carga) | `02_opentelemetry/app/` |
| Antipatrones de diseño | `03_antipatrones/` |
| Arquitectura Hexagonal | `04_hexagonal/src/` |
| KEDA y FaaS | `05_keda_faas/` |

---

## 01 — Stack de Observabilidad

Levanta Prometheus, Grafana, Jaeger y el OTel Collector:

```bash
cd 01_observabilidad/docker
docker compose up -d
```

| Herramienta | URL | Credenciales |
|-------------|-----|--------------|
| Grafana | http://localhost:3000 | admin / admin123 |
| Prometheus | http://localhost:9090 | — |
| Jaeger | http://localhost:16686 | — |

---

## 02 — App instrumentada con OpenTelemetry

La app genera las 3 señales (trazas, métricas, logs) en cada request.

```bash
# Terminal 1 — levantar la app en :8081
cd 02_opentelemetry/app
uv sync
uv run python main.py

# Terminal 2 — generar tráfico continuo
cd 02_opentelemetry/app
uv run python generador_carga.py
```

**En Jaeger** → buscar servicio `tienda-service` → ver spans anidados con atributos de negocio

**En Prometheus** → consultar:
```promql
pedidos_total
rate(pedidos_total[2m])
histogram_quantile(0.99, rate(pedido_latencia_ms_bucket[2m]))
```

**En Grafana** → Explore → datasource Prometheus → usar las mismas queries

### Buenas prácticas — Observabilidad

| Práctica | Anti-práctica |
|----------|---------------|
| Las 3 señales correlacionadas (logs con trace_id) | Logs de texto plano sin estructurar |
| Definir SLOs antes de instrumentar | Instrumentar todo y luego buscar qué ver |
| Alertar por error budget burn rate | Alert: "CPU > 80%" sin contexto de negocio |
| Logs estructurados en JSON | `print("Error: " + str(e))` |
| Un TraceId por request de extremo a extremo | Trazas que mueren en el primer servicio |

### Buenas prácticas — OpenTelemetry

| Práctica | Por qué importa |
|----------|-----------------|
| Auto-instrumentación primero, manual después | Captura el 80% del valor sin código |
| Propagar `traceparent` en HTTP y colas | Sin esto las trazas quedan fragmentadas |
| Etiquetar spans con atributos de negocio | Permite filtrar trazas por dimensión de negocio |
| Sampling adaptativo en producción (1-10%) | Trazar el 100% destruye el rendimiento |
| Collector como sidecar o DaemonSet | Evita vendor lock-in y desacopla el backend |

---

## 03 — Antipatrones de diseño

Archivos para revisar y comparar:

```
03_antipatrones/
├── before/
│   ├── monolito_distribuido.py    ← cadena síncrona, fallo en cascada
│   └── servicio_crud_anemico.py   ← endpoints = tablas, sin lógica de dominio
└── after/
    └── pedidos_correcto.py        ← comunicación asíncrona, comandos semánticos
```

### Los 3 antipatrones

```
✗ MONOLITO DISTRIBUIDO          ✓ CORRECCIÓN
  A → B → C → D (síncrono)       A publica evento
  Falla D = falla todo            B, C, D consumen independientemente

✗ SHARED LIBRARY CON LÓGICA    ✓ CORRECCIÓN
  lib-negocio v1.2 en 8 repos     Cada servicio es dueño de su lógica
  Cambio = deploy coordinado      Comunicación por API/evento

✗ SERVICIO CRUD ANÉMICO         ✓ CORRECCIÓN
  GET/POST/PUT/DELETE a tabla     Comandos semánticos: confirmarPedido()
  Sin invariantes, sin eventos    Reglas de negocio en el dominio
```

| Antipatrón | Señal de alerta | Remedio |
|------------|-----------------|---------|
| Monolito Distribuido | Despliegas N servicios a la vez | Comunicación asíncrona por eventos |
| Shared Library con Lógica | Cambio en la lib afecta todos los repos | Duplicar lógica simple; API para lógica compleja |
| CRUD Anémico | Endpoints = tablas de BD | Modelar comandos y queries de dominio |

---

## 04 — Arquitectura Hexagonal

```bash
cd 04_hexagonal/src
uv sync

# Tests del dominio — sin BD, sin red, sin Docker
uv run pytest test_dominio.py -v

# API REST en :8082
uv run python adaptadores.py
```

Probar la API:
```bash
# Crear pedido
curl -X POST "http://localhost:8082/pedidos?cliente_id=cliente-1" \
  -H "Content-Type: application/json" \
  -d '[{"producto_id":"laptop","cantidad":1,"precio":1200.0}]'

# Confirmar pedido (usar el pedido_id del response anterior)
curl -X POST "http://localhost:8082/pedidos/{pedido_id}/confirmar"
```

Documentación interactiva: http://localhost:8082/docs

### Estructura del proyecto

```
04_hexagonal/src/
├── dominio.py       ← Domain Core: entidades, reglas de negocio, ports (interfaces)
├── adaptadores.py   ← Adaptadores: FastAPI (entrada), memoria (salida)
└── test_dominio.py  ← Tests unitarios del dominio puro
```

### Buenas prácticas — Arquitectura Hexagonal

| Práctica | Señal de que lo estás haciendo bien |
|----------|-------------------------------------|
| El Domain Core no importa ningún framework | `import fastapi` en dominio → violación |
| Los Ports son interfaces/Protocols | Puedes tener 2 adaptadores del mismo port (test + producción) |
| Los tests del dominio corren sin levantar nada | `pytest` en < 1 segundo sin Docker |
| La lógica de orquestación va en el Application Service | El controlador HTTP no toma decisiones de negocio |
| Un Port por responsabilidad | No mezcles `PedidoRepo` con `NotificacionService` en un port |

---

## 05 — KEDA y FaaS

```bash
# Demo FaaS local (sin cloud)
cd 05_keda_faas
uv run python faas_demo.py

# KEDA en Kubernetes (requiere kubectl + KEDA instalado)
kubectl apply -f 05_keda_faas/keda-scaledobject.yaml
kubectl get scaledobject -n produccion
kubectl get hpa -n produccion -w
```

### Comparativa de costo — FaaS vs VM

```
Caso: función que corre 500 veces/mes, 2 min por ejecución, 512 MB RAM

FaaS (AWS Lambda):
  Invocaciones: 500 × $0.0000002          = $0.0001
  Cómputo:      500 × (120s × 0.5 GB)
                × $0.0000166667            = $0.50
  TOTAL: ~$0.50/mes

EC2 t3.micro (siempre encendido):
  $0.0104/hora × 24h × 30d = $7.49/mes

Ahorro con FaaS: $6.99/mes (93%) — pero con Cold Start de ~2-5s
Usar EC2 cuando: tráfico constante alto o cold start inaceptable
```

### Buenas prácticas — KEDA y FaaS

| Práctica | Descripción |
|----------|-------------|
| Escalar por métricas de negocio | Lag de cola > 1000 es más útil que CPU > 70% |
| `minReplicaCount: 0` solo si el cold start es tolerable | APIs síncronas de usuario: nunca a cero |
| Usar `cooldownPeriod` | Sin cooldown: escala arriba/abajo cada segundo |
| FaaS para workloads esporádicos y cortos (< 15 min) | Reportes nocturnos, webhooks, procesamiento de imágenes |
| Provisioned Concurrency para cold start crítico | Mantiene instancias "calientes" pagando un fijo |

---

## Métricas DORA — Referencia

| Métrica | Elite | Cómo medirla |
|---------|-------|--------------|
| Lead Time for Changes | < 1 hora | Timestamp commit → timestamp deploy |
| MTTR | < 1 hora | Timestamp alerta → timestamp resolución |
| Latencia P99 | Según SLO | `histogram_quantile(0.99, rate(...))` |
| Deployment Frequency | Múltiples al día | Pipelines exitosos por día |
| Change Failure Rate | < 5% | Deploys con rollback / total deploys |

---

## Referencia rápida de comandos

```bash
# Terminal 1 — Infra (Prometheus, Grafana, Jaeger, OTel Collector)
cd 01_observabilidad/docker && docker compose up -d

# Terminal 2 — App OpenTelemetry
cd 02_opentelemetry/app && uv sync && uv run python main.py

# Terminal 3 — Generador de carga
cd 02_opentelemetry/app && uv run python generador_carga.py

# Terminal 4 — Tests hexagonal
cd 04_hexagonal/src && uv sync && uv run pytest test_dominio.py -v

# Terminal 4 (opcional) — API hexagonal
cd 04_hexagonal/src && uv run python adaptadores.py

# Terminal 5 — Demo FaaS
cd 05_keda_faas && uv run python faas_demo.py
```

| Servicio | URL |
|----------|-----|
| Grafana | http://localhost:3000 (admin / admin123) |
| Prometheus | http://localhost:9090 |
| Jaeger | http://localhost:16686 |
| App API | http://localhost:8081/docs |
| Hexagonal API | http://localhost:8082/docs |
