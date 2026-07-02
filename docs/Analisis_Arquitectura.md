# Análisis Multidimensional de la Arquitectura - Ecosistema AquaSmart

Este documento presenta el análisis técnico formal no funcional de la solución de software del ecosistema **AquaSmart**, evaluando el desempeño de la arquitectura distribuida ante los 9 pilares obligatorios de evaluación y las estrategias de gestión operativa.

---

## 1. Análisis de los 9 Pilares de Arquitectura

### 1.1. Caché
*   **Estrategia**: Patrón *Cache-Aside* (Lectura-Escritura perezosa) implementado en el contenedor Redis.
*   **Implementación**:
    *   **Catálogo de Especies (`GET /species`)**: Al ser un recurso estático de baja variabilidad, se almacena en caché en Redis como un string JSON con un Time-To-Live (TTL) de 60 segundos. Reduce los accesos de lectura redundantes a PostgreSQL.
    *   **Compatibilidad Biológica (`POST /compatibility/check`)**: Operación costosa en CPU por el Motor Strategy. Se indexa bajo la clave `compatibility_{aquarium_id}_{species_id}` con un TTL de 120 segundos.
*   **Invalidación**: Al registrar un pez exitosamente en una pecera, el servicio invalida de inmediato todas las claves asociadas a esa pecera (`compatibility_{aquarium_id}_*`), garantizando consistencia de datos de inmediato.

### 1.2. Balanceo
*   **Esquema**: El API Gateway actúa como balanceador de carga de entrada (Proxy reverso).
*   **Mecanismo**: Los microservicios `core_service` e `ingestion_service` son 100% *stateless* (sin estado local), lo que permite que múltiples réplicas se ejecuten en paralelo bajo un orquestador (como Kubernetes o Docker Swarm).
*   **Distribución**: En producción, el balanceador de carga distribuye el tráfico utilizando un algoritmo *Round-Robin* (o *Least Connections* para ingesta pesada) hacia los pods disponibles.

### 1.3. Indexación
*   **Base de Datos Relacional (PostgreSQL)**:
    *   Índices B-Tree automáticos en las claves primarias (`id`).
    *   Índices B-Tree explícitos en llaves foráneas: `aquariums(user_id)` y `fish(aquarium_id)` para acelerar los *JOINs* necesarios al consultar el estado de las peceras y sus habitantes.
*   **Base de Datos de Series Temporales (InfluxDB)**:
    *   El campo `aquarium_id` se define estrictamente como un **Tag** (metadato indexado) y no como un Field. Esto permite consultas analíticas de telemetría a nivel de milisegundos filtradas por pecera sin penalizar la velocidad por barridos secuenciales (*full-scans*).

### 1.4. Redundancia
*   **Persistencia**:
    *   **PostgreSQL**: Configuración en clúster *Primary-Replica* (Activo-Pasivo). Las escrituras ocurren en el nodo principal, y las lecturas se distribuyen entre las réplicas de solo lectura.
    *   **InfluxDB**: Almacenamiento respaldado en volúmenes persistentes redundantes (AWS EBS con RAID).
*   **Infraestructura**: Despliegue multi-zona de disponibilidad (Multi-AZ) para que la caída de un centro de datos físico no interrumpa la continuidad del servicio.

### 1.5. Disponibilidad
*   **Resiliencia**: Tolerancia a fallos mediante desacoplamiento por colas.
*   **Escenario de Falla**: Si el motor de notificaciones o el servidor SMTP fallan, el microservicio `ingestion_service` sigue recibiendo datos IoT y encolando las alertas de peligro de forma normal en RabbitMQ. Los mensajes se retienen de forma persistente y segura en la cola. Tan pronto el worker se recupera, procesa los mensajes acumulados sin perder ninguna telemetría crítica ni dejar al usuario sin su diagnóstico.

### 1.6. Concurrencia
*   **Inundación de Datos (Data Flooding)**: Los dispositivos ESP32 envían mediciones cada pocos segundos.
*   **Estrategia**:
    *   **FastAPI**: Diseñado sobre el servidor ASGI (Uvicorn) utilizando el modelo asíncrono no bloqueante basado en eventos (corrutinas *async/await*). Puede manejar miles de sockets concurrentes con un mínimo consumo de memoria.
    *   **RabbitMQ**: Actúa como un amortiguador (*buffer*) de picos de carga. Si 10,000 acuarios envían una alerta al mismo tiempo, RabbitMQ retiene el tráfico concurrente y lo despacha de forma secuencial y controlada hacia la Lambda consumidora según su capacidad.

### 1.7. Latencia
*   **Latencias Objetivo**:
    *   Petición HTTP a API Gateway + Caché Redis: `< 15ms`.
    *   Consulta transaccional con JOINs complejos a PostgreSQL: `< 70ms`.
    *   Ingesta y escritura asíncrona en InfluxDB: `< 10ms`.
    *   Propagación de mensaje en cola RabbitMQ hacia procesamiento Lambda: `< 50ms`.

### 1.8. Costo y Proyección
*   **Proyección de Costo Mensual Estimado en Nube (AWS - Carga de 1000 Peceras)**:
    1.  **API Gateway (HTTP API)**: $3.50 USD.
    2.  **AWS Fargate (2 Pods para Core y 2 para Ingesta)**: $32.00 USD.
    3.  **Amazon RDS PostgreSQL (db.t4g.micro - Multi-AZ)**: $28.00 USD.
    4.  **Amazon ElastiCache Redis (cache.t4g.micro)**: $16.00 USD.
    5.  **Amazon EC2 (1 Instancia para InfluxDB y RabbitMQ)**: $15.00 USD.
    6.  **AWS Lambda (Alert Processing - 1M ejecuciones)**: $1.20 USD.
    *   **Costo Total Estimado**: `~$95.70 USD / mes`.

### 1.9. Performance y Escalabilidad
*   **Escalado Horizontal**:
    *   El orquestador de contenedores utiliza HPA (*Horizontal Pod Autoscaler*) para clonar dinámicamente las réplicas del `core_service` si el uso de CPU supera el 70%.
    *   La Lambda consumidora se autoescala dinámicamente basándose en la métrica del tamaño de mensajes en la cola (`queue_depth`) de RabbitMQ, permitiendo procesar alertas en paralelo bajo picos extremos.

---

## 2. Gestión Operativa y Calidad

### 2.1. Gestión de Logs y Monitoreo (Observabilidad)
*   **Logs**: Cada contenedor escribe logs estructurados en formato JSON directo a la salida estándar (`stdout`). Estos logs son recolectados de forma no invasiva por un agente ligero (**FluentBit** o **Promtail**) y centralizados en un almacén de datos (como **Grafana Loki** o **Elasticsearch**).
*   **Monitoreo**: Exposición de métricas en formato estándar de Prometheus en el API Gateway y RabbitMQ. Permite visualizar tiempos de respuesta, latencias, número de mensajes encolados y tasa de aciertos del caché (*cache hit ratio*) en un tablero unificado de **Grafana**.

### 2.2. Integración y Despliegue Continuo (CI/CD)
*   El repositorio cuenta con una configuración estándar de Pipeline de Integración Continua (como **GitHub Actions**):
    1.  **Etapa de Lints y Tests**: Ejecuta validadores sintácticos de código (flake8) y pruebas unitarias automáticas con pytest.
    2.  **Etapa de Construcción**: Compila las imágenes Docker de cada microservicio en paralelo.
    3.  **Etapa de Publicación**: Sube las imágenes versionadas a un registro de imágenes privado (como AWS ECR o Docker Hub) listas para su actualización automática (*Rolling Update*) en producción.
