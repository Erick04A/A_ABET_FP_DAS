# Ecosistema AquaSmart - Arquitectura de Software

Este repositorio contiene la implementación del ecosistema **AquaSmart**, un sistema distribuido y tolerante a fallos para el monitoreo de acuarios y la verificación de compatibilidad biológica de especies. 

El proyecto cumple con la totalidad de los requisitos técnicos solicitados en el enunciado:
1.  **3 Aplicaciones Colaborativas**: Capa Transaccional, Capa de Ingesta IoT, y Capa Serverless (LocalStack Lambda).
2.  **Exposición Centralizada**: Exposición federada a través de un **API Gateway**.
3.  **Persistencia Híbrida en Docker**: PostgreSQL (relacional), InfluxDB (series temporales) y Redis (caché).
4.  **Patrón de Colas**: RabbitMQ como broker para desacoplamiento y concurrencia.
5.  **Patrón de Eventos Serverless**: Invocación por evento en un contenedor emulado de AWS Lambda (LocalStack).
6.  **Patrones de Diseño de Código**: Implementación del patrón de diseño **Strategy** para la validación de compatibilidad biológica.

---

## 1. Requisitos Previos

Asegúrate de tener instalados:
*   [Docker Desktop](https://www.docker.com/products/docker-desktop/)
*   [Docker Compose](https://docs.docker.com/compose/)
*   Python 3.10 o superior (en el sistema host para el script de despliegue).

---

## 2. Instrucciones de Ejecución y Despliegue

### Paso 1: Levantar la Infraestructura en Docker
Levanta los contenedores del ecosistema (incluyendo LocalStack para las funciones Lambda y el Alert Bridge) con el siguiente comando:

```bash
docker-compose up --build
```

Esto levantará los siguientes servicios:
*   `api_gateway` en puerto `8000` (Swagger expuesto en `http://localhost:8000/docs`)
*   `localstack` en puerto `4566` (Emulador de AWS Lambda)
*   `alert_bridge` (Consumidor puente entre RabbitMQ y LocalStack)
*   `postgres_db` en puerto `5432`
*   `redis_cache` en puerto `6379`
*   `influx_db` en puerto `8086`
*   `rabbitmq_broker` en puerto `5672` (consola en `http://localhost:15672`)

### Paso 2: Desplegar la Función Lambda en LocalStack
Desde una nueva terminal en tu máquina host, asegúrate de tener instalado `boto3` e inicia el despliegue automático de la función Lambda:

```bash
# 1. Instalar la librería cliente de AWS en tu entorno Python
pip install boto3

# 2. Ejecutar el script de empaquetado y despliegue
python notification_lambda/deploy_lambda.py
```
*Este script comprimirá `handler.py` en un zip y registrará la función `notification_lambda` en el servicio local de LocalStack.*

---

## 3. Pruebas de Verificación y Demostración

### A. Documentación Swagger Unificada
Abre tu navegador e ingresa a:  
👉 **`http://localhost:8000/docs`**

Swagger interactivo expuesto por el API Gateway con un diseño claro premium y relieve 3D interactivo.

---

### B. Probar el Flujo de Eventos Serverless (IoT -> RabbitMQ -> Bridge -> LocalStack Lambda)

Envía una telemetría con parámetros biológicos extremos (simulando un fallo físico en el acuario):
*   `ph`: 4.5 (Peligro de acidosis, objetivo = 6.2)
*   `temp_c`: 32.0°C (Peligro de shock térmico, objetivo = 28.0°C)
*   `ammonia`: 0.15 ppm (Tóxico y mortal, límite seguro = 0.05 ppm)

```bash
curl -X POST "http://localhost:8000/api/v1/telemetry/telemetry" \
     -H "Content-Type: application/json" \
     -d "{\"aquarium_id\": 1, \"ph\": 4.5, \"temp_c\": 32.0, \"ammonia\": 0.15}"
```

#### Trazabilidad del flujo completo:
1.  **Ingesta IoT**: `ingestion_service` recibe los datos, los escribe en **InfluxDB** y, al detectar los parámetros fuera de rango, publica la alerta en la cola `aquasmart_alerts` en **RabbitMQ**.
2.  **Puente de Eventos**: El contenedor `alert_bridge` consume el mensaje y realiza una llamada **boto3** invoking `notification_lambda` de forma asíncrona (`InvocationType='Event'`) en **LocalStack**.
3.  **Ejecución de Lambda**: LocalStack levanta un contenedor independiente para ejecutar la función `handler.lambda_handler`. Este consulta al `core_service` vía HTTP para obtener los peces del acuario e imprime el diagnóstico en sus logs.

#### Verificación de Logs:
Revisa los logs del contenedor de LocalStack para observar la ejecución y el diagnóstico de la Lambda:
```bash
docker logs aquasmart_localstack
```
O también puedes monitorear los logs del puente de mensajería:
```bash
docker logs aquasmart_bridge
```

---

## 4. Estructura de Documentación

Los entregables documentales obligatorios y análisis están en la carpeta `docs/`:
*   **[Análisis de Arquitectura](docs/Analisis_Arquitectura.md)**: El análisis formal detallado de los 9 pilares (Caché, Balanceo, Indexación, Redundancia, Disponibilidad, Concurrencia, Latencia, Costos, Performance) y estrategias operativas.
*   **[Modelo C4](docs/C4_Model.md)**: Diagramas interactivos de Contexto, Contenedores y Componentes escritos en Mermaid.
*   **[Especificaciones Swagger](docs/Swagger_Specs.json)**: JSON estructurado de OpenAPI para importar directamente en Swagger Hub o Postman.
