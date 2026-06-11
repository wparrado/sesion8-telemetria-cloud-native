# Sesión 8 — Guía del Instructor
## Telemetría, Código Limpio y Cloud-Native

---

## Mapa de la sesión

| # | Tema | Diapositiva | Dinámica | Ejemplo ejecutable |
|---|------|-------------|----------|--------------------|
| 33 | Observabilidad (3 señales) | 4 | Diagnóstico ciego | `01_observabilidad/` |
| 34 | OpenTelemetry | 5 | Propagación de TraceId | `02_opentelemetry/` |
| — | Prometheus + Grafana | 6 | Construir dashboard | `01_observabilidad/docker/` |
| — | IA / AIOps | 7 | Detección de anomalías | (conceptual) |
| 35 | Métricas de calidad | 8 | Medir Lead Time real | (cálculo en pizarrón) |
| 36 | Antipatrones | 10 | Audit de código | `03_antipatrones/` |
| 37 | Arquitectura Hexagonal | 11 | Mapeo dominio→hexágono | `04_hexagonal/` |
| 38 | Orquestadores | 12 | Noisy Neighbor | (diagramas) |
| 39 | KEDA y FaaS | 13 | Calculadora de costo | `05_keda_faas/` |

---

## TEMA 33 — Observabilidad: Las 3 Señales

### Dinámica: "El Sistema Caja Negra" (15 min)

**Objetivo:** que los estudiantes sientan la diferencia entre monitoreo reactivo y observabilidad proactiva.

**Pasos:**
1. Mostrar en pantalla solo métricas de CPU/RAM (pico al 90%) y preguntar:
   > *"¿Qué está fallando? ¿En qué microservicio? ¿Desde cuándo?"*
2. Esperar respuestas (nadie puede saberlo con solo CPU).
3. Mostrar el mismo pico pero ahora con traza distribuida + log estructurado.
4. Preguntar de nuevo: ahora el estudiante puede decir el servicio, el endpoint, el usuario afectado.
5. Conclusión dirigida: **"El monitoreo dice qué; la observabilidad dice por qué y dónde."**

**Variante de participación:** dividir en grupos y darle a cada uno solo UNA señal (grupo A: solo logs, grupo B: solo métricas, grupo C: trazas). Deben diagnosticar el mismo incidente. Al final comparan.

### Ejemplo ejecutable

```bash
cd 01_observabilidad/docker
docker compose up -d
# Abrir: http://localhost:3000  (Grafana admin/admin123)
# Abrir: http://localhost:9090  (Prometheus)
# Abrir: http://localhost:16686 (Jaeger)
```

Luego en otra terminal generar tráfico:
```bash
cd 02_opentelemetry/app
uv sync                          # instala dependencias en .venv
uv run python main.py &          # levanta la app en :8080
uv run python generador_carga.py
```

**Qué mostrar:**
- En Jaeger: buscar `tienda-service` → ver un trace con spans anidados → apuntar el TraceId
- En Prometheus: `pedidos_total` y `pedido_latencia_ms_bucket`
- En Grafana: importar dashboard ID 3662 (JVM) o 11159 (FastAPI) para mostrar la integración

### Buenas Prácticas — Observabilidad

| Práctica | Anti-práctica |
|----------|---------------|
| Usar las 3 señales correlacionadas (logs con trace_id) | Logs de texto plano sin estructurar |
| Definir SLOs antes de instrumentar | Instrumentar todo y luego buscar qué ver |
| Alertar por error budget burn rate, no por umbrales fijos | Alert: "CPU > 80%" sin contexto de negocio |
| Logs estructurados en JSON (campo por campo) | `print("Error: " + str(e))` |
| Un TraceId por request de negocio de extremo a extremo | Trazas que mueren en el primer servicio |

---

## TEMA 34 — OpenTelemetry: Instrumentación y Propagación

### Dinámica: "Sigue el hilo rojo" (10 min)

**Objetivo:** visualizar cómo un TraceId cruza múltiples servicios.

**Pasos:**
1. Dibujar en pizarrón 4 cajas: API Gateway → Pedidos → Inventario → Facturación.
2. Pedir a 4 voluntarios que sean los "servicios".
3. Pasar una tarjeta con un UUID (= TraceId) de mano en mano mientras "procesan" la solicitud.
4. Cada voluntario anota su tiempo en la tarjeta (= SpanId + timestamp).
5. Al final, mostrar cómo esa tarjeta reconstituye la traza completa.

**Mensaje clave:** *"OpenTelemetry es el estándar que hace que todos los servicios hablen el mismo idioma para esa tarjeta."*

### Buenas Prácticas — OpenTelemetry

| Práctica | Por qué importa |
|----------|-----------------|
| Auto-instrumentación primero, manual después | Captura el 80% del valor sin código |
| Propagar `traceparent` en todas las llamadas HTTP y mensajes de cola | Sin esto las trazas quedan fragmentadas |
| Etiquetar spans con atributos de negocio (`pedido.id`, `cliente.region`) | Permite filtrar trazas por dimensión de negocio |
| Usar Sampling adaptativo en producción (1-10%) | Trazar el 100% en producción destruye el rendimiento |
| Desplegar el Collector como sidecar o DaemonSet | Evita vendor lock-in y desacopla el backend |

---

## TEMA 35 — Métricas de Calidad

### Dinámica: "Medir nuestro propio Lead Time" (10 min)

**Pasos:**
1. Pedirle a los estudiantes que abran GitHub/GitLab de su empresa o proyecto.
2. Calcular en vivo: fecha del primer commit de una feature → fecha del merge a main → fecha del deploy a producción.
3. Anotar los 3 tiempos en pizarrón para 3-4 estudiantes distintos.
4. Calcular el promedio del grupo.
5. Comparar con benchmark DORA: Elite = < 1 hora, Low = > 6 meses.

**Pregunta de reflexión:**
> *"¿Qué parte del proceso consume el 80% del tiempo? ¿El desarrollo o el proceso de aprobación?"*

### Buenas Prácticas — Métricas de Calidad

| Métrica | Valor objetivo (DORA Elite) | Cómo medirla |
|---------|----------------------------|--------------|
| Lead Time for Changes | < 1 hora | Timestamp commit → timestamp deploy |
| MTTR | < 1 hora | Timestamp alerta → timestamp resolución |
| Latencia P99 | Depende del SLO (ej: < 500ms) | `histogram_quantile(0.99, rate(...))` en PromQL |
| Deployment Frequency | Múltiples al día | Conteo de pipelines exitosos por día |
| Change Failure Rate | < 5% | Deploys con rollback / total deploys |

---

## TEMA 36 — Antipatrones de Diseño

### Dinámica: "Audit de Código" (20 min)

**Objetivo:** que los estudiantes identifiquen antipatrones por sí mismos antes de revelar la solución.

**Pasos:**
1. Proyectar `03_antipatrones/before/monolito_distribuido.py` sin decir qué está mal.
2. Preguntar: *"¿Qué problemas ven aquí?"* Dar 3 minutos para que anoten individualmente.
3. Poner en grupos de 3 para compartir.
4. Revelar los problemas (cadena síncrona, fallo en cascada, deploy acoplado).
5. Mostrar `03_antipatrones/after/pedidos_correcto.py` y discutir la diferencia.
6. Repetir con `servicio_crud_anemico.py`.

**Pregunta trampa útil:**
> *"¿Cuántos de ustedes tienen exactamente este patrón en producción hoy?"* (normalmente muchas manos se levantan)

### Los 3 Antipatrones — Resumen Visual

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

### Buenas Prácticas — Antipatrones

| Antipatrón | Señal de alerta | Remedio |
|------------|-----------------|---------|
| Monolito Distribuido | Despliegas N servicios a la vez | Comunicación asíncrona por eventos |
| Shared Library con Lógica | Cambio en la lib afecta todos los repos | Duplicar lógica simple; API para lógica compleja |
| CRUD Anémico | Endpoints = tablas de BD | Modelar comandos y queries de dominio |

---

## TEMA 37 — Arquitectura Hexagonal

### Dinámica: "Mapea tu dominio al hexágono" (25 min)

**Objetivo:** que cada estudiante dibuje la arquitectura hexagonal de un servicio real de su empresa.

**Instrucciones:**
1. Cada estudiante elige un microservicio que conoce bien.
2. Identifica y lista:
   - **Domain Core**: ¿qué reglas de negocio son puras? (sin BD, sin HTTP)
   - **Ports de entrada**: ¿qué operaciones expone?
   - **Ports de salida**: ¿qué necesita del exterior? (BD, email, cola)
   - **Adaptadores**: ¿qué frameworks/librerías implementan cada port?
3. Dibujar el hexágono en papel o Excalidraw.
4. Socializar 2-3 dibujos y discutir si el dominio está "limpio".

**Pregunta clave para el debate:**
> *"Si cambiaras PostgreSQL por DynamoDB, ¿cuántos archivos tendrías que tocar? ¿Solo el adaptador o también el dominio?"*

### Ejemplo ejecutable

```bash
cd 04_hexagonal/src
uv sync                              # instala dependencias en .venv
uv run pytest test_dominio.py -v     # tests sin BD ni red
uv run python adaptadores.py         # levanta API en :8081
# Probar:
curl -X POST "http://localhost:8082/pedidos?cliente_id=cliente-1" \
  -H "Content-Type: application/json" \
  -d '[{"producto_id":"laptop","cantidad":1,"precio":1200.0}]'
```

**Punto de discusión al mostrar los tests:**
> *"Estos tests no tienen mocks de BD. ¿Por qué? Porque el dominio no sabe que existe una BD. Eso es el hexágono funcionando."*

### Buenas Prácticas — Arquitectura Hexagonal

| Práctica | Señal de que lo estás haciendo bien |
|----------|-------------------------------------|
| El Domain Core no importa ningún framework | `import fastapi` en dominio → violación |
| Los Ports son interfaces/Protocols, no clases concretas | Puedes tener 2 adaptadores del mismo port (test + producción) |
| Los tests del dominio corren sin levantar nada | `pytest` en < 1 segundo sin Docker |
| La lógica de orquestación va en el Application Service | El controlador HTTP no toma decisiones de negocio |
| Un Port por responsabilidad | No mezcles `PedidoRepo` con `NotificacionService` en un port |

---

## TEMA 38 — Orquestadores y Noisy Neighbor

### Dinámica: "El vecino ruidoso" (10 min)

**Objetivo:** entender por qué los `limits/requests` en Kubernetes son críticos.

**Escenario narrado:**
> *"Imaginad que vivís en un edificio de apartamentos (el nodo). Un vecino empieza a hacer una fiesta (CPU spike). Sin reglas, roba electricidad de todos los demás. El portero (Kubernetes) necesita contratos (limits) para garantizar que cada apartamento tiene lo mínimo que pagó (requests)."*

**Preguntas de reflexión:**
1. *¿Qué pasa si `limits` es demasiado bajo? (OOMKilled, throttling)*
2. *¿Qué pasa si `requests` es 0? (el scheduler no puede planificar bien)*
3. *¿Qué es un Operator y en qué se diferencia de un Deployment normal?*

### Buenas Prácticas — Orquestadores

| Práctica | Descripción |
|----------|-------------|
| Siempre definir `requests` y `limits` | Sin requests el scheduler no planifica; sin limits el vecino ruidoso gana |
| Usar `LimitRange` por namespace | Fuerza mínimos y máximos para evitar workloads sin restricciones |
| Namespaces por equipo/entorno | Aislamiento lógico y control de cuotas por `ResourceQuota` |
| Liveness ≠ Readiness | Liveness reinicia el pod; Readiness lo saca del balanceador. No confundirlos. |
| Usar Operators para stateful workloads | Bases de datos, Kafka, Redis no deben gestionarse con Deployments simples |

---

## TEMA 39 — KEDA y FaaS

### Dinámica: "Calculadora de costo FaaS vs VM" (15 min)

**Objetivo:** que los estudiantes tomen la decisión de FinOps correcta para un caso dado.

**Escenario:**
> Tienen una función de procesamiento de reportes que se ejecuta 500 veces al mes, cada ejecución tarda 2 minutos y usa 512 MB de memoria.

**Cálculo en pizarrón:**
```
FaaS (AWS Lambda):
  Invocaciones: 500 × $0.0000002 = $0.0001
  Cómputo:      500 × (120s × 0.5 GB) × $0.0000166667 = $0.50
  TOTAL: ~$0.50/mes

EC2 t3.micro (siempre encendido):
  $0.0104/hora × 24h × 30d = $7.49/mes

Ahorro: $6.99/mes (93%) — pero con Cold Start de ~2-5s
```

**Pregunta de cierre:**
> *"¿En qué caso elegiríais EC2 sobre Lambda?" (tráfico constante alto, cold start inaceptable)*

### Ejemplo ejecutable KEDA

```bash
# Requiere kubectl + KEDA instalado en el cluster
kubectl apply -f 05_keda_faas/keda-scaledobject.yaml
kubectl get scaledobject -n produccion
kubectl get hpa -n produccion -w    # ver cómo KEDA gestiona el HPA

# Demo FaaS local (sin cloud):
python 05_keda_faas/faas_demo.py
```

### Buenas Prácticas — KEDA y FaaS

| Práctica | Descripción |
|----------|-------------|
| Escalar por métricas de negocio, no de hardware | Lag de cola > 1000 es más significativo que CPU > 70% |
| `minReplicaCount: 0` solo si el cold start es tolerable | APIs síncronas de usuario: nunca a cero |
| Usar `cooldownPeriod` para evitar flapping | Sin cooldown: escala arriba/abajo cada segundo |
| FaaS para workloads esporádicos y cortos (< 15 min) | Reportes nocturnos, webhooks, procesamiento de imágenes |
| Gestionar el Cold Start con Provisioned Concurrency | AWS/Azure permiten mantener instancias "calientes" pagando un fijo |
| Medir y traquear el costo por función en FinOps | `tag:function=facturacion` en el billing para atribución de costos |

---

## Cierre del módulo — "El Criterio del Arquitecto" (Diapositiva 14)

### Dinámica final: "El espectro de decisión" (10 min)

Dibujar en pizarrón la línea de la diapositiva:
```
Monolito → Modular → Microservicios → Cloud-Native
```

Preguntar a los estudiantes que ubiquen su sistema actual en esa línea y que justifiquen:
1. ¿Dónde están hoy?
2. ¿Dónde deberían estar en 2 años?
3. ¿Qué los detiene de avanzar?

**Mensaje de cierre:**
> *"La meta no es tener microservicios. La meta es tener el nivel correcto de complejidad para el tamaño de tu equipo y tu problema. Un monolito bien hecho bate a un monolito distribuido mal hecho cualquier día de la semana."*

---

## Comandos rápidos de referencia

```bash
# Terminal 1 — Levantar stack de observabilidad completo
cd 01_observabilidad/docker && docker compose up -d

# Terminal 2 — App instrumentada con OpenTelemetry
cd 02_opentelemetry/app && uv sync && uv run python main.py

# Terminal 3 — Generar tráfico con trazas
cd 02_opentelemetry/app && uv run python generador_carga.py

# Terminal 4 — Tests del dominio hexagonal (instantáneos, sin infraestructura)
cd 04_hexagonal/src && uv sync && uv run pytest test_dominio.py -v

# Terminal 4 (opcional) — Levantar API hexagonal
cd 04_hexagonal/src && uv run python adaptadores.py

# Terminal 5 — Demo FaaS con análisis de costo
cd 05_keda_faas && uv run python faas_demo.py

# Ver URLs
echo "Grafana:    http://localhost:3000  (admin/admin123)"
echo "Prometheus: http://localhost:9090"
echo "Jaeger:     http://localhost:16686"
echo "App API:    http://localhost:8081/docs"
echo "Hexagonal:  http://localhost:8082/docs"
```
