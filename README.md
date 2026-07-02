# 🌊 Ecosistema AquaSmart - Diseño & Arquitectura de Software Distribuido

Bienvenido a **AquaSmart**, un ecosistema distribuido de nivel profesional diseñado para el monitoreo automatizado de acuarios exóticos y la validación inteligente de compatibilidad biológica. 

Este proyecto fue desarrollado por **Erick Quinchiguango (AquaSmart)**, **Miguel Punin (EcoGrid)** y **Jordan Pozo (BioLoop)** como la solución consolidada para la evaluación de la materia *Diseño y Arquitectura de Software (ISWZ2202 - UDLA)*.

---

## 🚀 La Arquitectura por Dentro (Explicada sin rodeos)

En lugar de construir una aplicación monolítica tradicional, dividimos el sistema en **microservicios independientes y especializados** que se comunican de forma asíncrona mediante un broker de mensajería y eventos serverless.

```text
                                  [ Capa Física IoT (Cliente) ]
                                                │
                                    (HTTP POST / Telemetría)
                                                ▼
                                    ┌───────────────────────┐
                                    │      API GATEWAY      │ (Puerto 8000)
                                    └───────────┬───────────┘
                                                │ (Routing)
                        ┌───────────────────────┴───────────────────────┐
                        ▼                                               ▼
            ┌───────────────────────┐                       ┌───────────────────────┐
            │   Ingestion Service   │ (Puerto 8002)         │     Core Service      │ (Puerto 8001)
            └───────────┬───────────┘                       └───────────┬───────────┘
                        │                                               │
             (Escritura │ Publicación                                   │ (Persistencia)
             Temporal)  │ de Alerta                                     ▼
                        ▼                                   ┌───────────────────────┐
            ┌───────────────────────┐                       │     PostgreSQL DB     │ (Puerto 5432)
            │       InfluxDB        │ (Puerto 8086)         └───────────┬───────────┘
            └───────────────────────┘                                   ▲ (Cache-Aside)
                                                                        ▼
            ┌───────────────────────┐                       ┌───────────────────────┐
            │    RabbitMQ Broker    │ (Puerto 5672)         │      Redis Cache      │ (Puerto 6379)
            └───────────┬───────────┘                       └───────────────────────┘
                        │ (Mensaje de Alerta)
                        ▼
            ┌───────────────────────┐
            │     Alert Bridge      │ (Consumidor del evento)
            └───────────┬───────────┘
                        │ (Invocación Serverless Event)
                        ▼
            ┌───────────────────────┐
            │   LocalStack Engine   │ (Puerto 4566)
            │  ┌─────────────────┐  │
            │  │  AWS Lambda     │  │ ──(Consulta HTTP)──> [ Core Service ]
            │  │  handler.py     │  │
            │  └─────────────────┘  │
            └───────────────────────┘
```

### 🛡️ 1. El Guardián de la Puerta: API Gateway (`api_gateway`)
Toda la comunicación externa con el frontend, app móvil o los dispositivos IoT pasa por este único punto.
*   **Enrutamiento Inteligente**: Redirige dinámicamente las llamadas hacia la ingesta (`/api/v1/telemetry/*`) o hacia la capa transaccional (`/api/v1/core/*`).
*   **Documentación Viva (Swagger Premium)**: Fusiona las especificaciones individuales de los microservicios en el arranque del sistema y expone un **Swagger UI interactivo y estilizado con relieve 3D en Light Mode**.

### 🧪 2. El Motor Transaccional: Core Service (`core_service`)
Maneja las entidades de negocio (usuarios, peceras, peces) y el catálogo biológico.
*   **Patrón Strategy (SOLID/POO)**: La validación de compatibilidad biológica utiliza polimorfismo. Hay estrategias específicas para evaluar compatibilidad por parámetros químicos (pH), físicos (temperatura) y comportamiento agresivo de la especie.
*   **Cache-Aside (Redis)**: Las lecturas del catálogo de especies se almacenan en caché para garantizar latencias mínimas y evitar saturar la base de datos relacional.
*   **Persistencia Relacional (PostgreSQL)**: Almacena de forma estructurada los usuarios, peceras y sus peces.

### 📡 3. El Devorador de Telemetría IoT: Ingestion Service (`ingestion_service`)
Optimizado para recibir y almacenar ráfagas constantes de datos de sensores ESP32.
*   **Series Temporales (InfluxDB)**: La telemetría se guarda directamente en InfluxDB, la cual está diseñada para soportar consultas analíticas complejas sobre datos históricos indexados en el tiempo.
*   **Gestión de Alertas**: Si una lectura de pH, temperatura o amoníaco supera los límites seguros del acuario, el servicio publica un mensaje en la cola `aquasmart_alerts` en **RabbitMQ** y responde de inmediato al sensor, desacoplando el tiempo de procesamiento pesado.

### ⚡ 4. El Cerebro Reactivo Serverless: Lambda & LocalStack
Para cumplir con el requerimiento estricto de funciones *Serverless*, se refactorizó la arquitectura eliminando procesos persistentes redundantes:
*   **LocalStack**: Emula el entorno cloud de AWS Lambda localmente.
*   **Alert Bridge**: Un puente de eventos que consume la cola de alertas y dispara de forma asíncrona la función Lambda `notification_lambda` en LocalStack usando `boto3`.
*   **AWS Lambda (`handler.lambda_handler`)**: La función se levanta de forma efímera únicamente cuando hay una alerta. Consulta al `core_service` por DNS interna de Docker (`http://core_service:8000`) para saber qué peces habitan el acuario afectado y emite un diagnóstico y sugerencias de tratamiento inmediatas en consola.

---

## 📈 Monitoreo en Tiempo Real (Prometheus + Grafana)
Integrado de manera nativa en el ecosistema:
*   **Prometheus (Puerto 9090)**: Raspa de forma automática las métricas operativas del broker de RabbitMQ (tasa de mensajes, tamaño de colas, consumidores activos).
*   **Grafana (Puerto 3000)**: Expone un panel visual completo para monitorear el flujo de datos del ecosistema en tiempo real (Usuario: `admin` / Password: `admin`).

---

## 🛠️ Cómo Ponerlo a Correr (Paso a Paso)

### 1. Iniciar la Infraestructura de Contenedores
Levanta los 11 contenedores del ecosistema en segundo plano:
```bash
docker-compose up --build -d
```

### 2. Desplegar la Función Lambda en LocalStack
Instala la librería de AWS y publica la función serverless comprimida:
```bash
# Asegúrate de usar tu entorno virtual de Python
pip install boto3
python notification_lambda/deploy_lambda.py
```
*Si la función ya está creada, el script actualizará automáticamente el código binario sin detener LocalStack.*

### 3. Simular una Alerta de Ingesta (Prueba End-to-End)
Envía un payload de telemetría con amoníaco sumamente tóxico (0.15 ppm) para activar el flujo de alarmas:
```bash
curl -X POST "http://localhost:8000/api/v1/telemetry/telemetry" \
     -H "Content-Type: application/json" \
     -d "{\"aquarium_id\": 1, \"ph\": 4.5, \"temp_c\": 32.0, \"ammonia\": 0.15}"
```

#### Trazabilidad del Log de Ejecución:
*   Verifica los logs del puente de alertas:
    ```bash
    docker logs aquasmart_bridge
    ```
    *(Verás: `[Bridge] Invocando función Lambda 'notification_lambda' en LocalStack... Código de respuesta: 202`)*
*   Verifica los logs del motor serverless para observar el reporte y los peces en riesgo:
    ```bash
    docker logs aquasmart_localstack
    ```

---

## 🧑‍💻 Calidad de Software, Git y CI/CD

*   **Pipeline de CI/CD**: El archivo `.github/workflows/ci_cd.yml` corre pruebas unitarias con `pytest`, valida el formateo de código con `flake8` y compila las imágenes de Docker automáticamente ante cada commit en la rama `main`.
*   **Estrategia Git**: El repositorio local está limpio de archivos temporales mediante un `.gitignore` estricto y cuenta con un historial de commits semánticos estructurado.
*   **Mantenibilidad de Logs**: Los logs se imprimen de forma directa y limpia gracias a la configuración de no-búfer (`PYTHONUNBUFFERED=1`) en todas las imágenes de Docker.
