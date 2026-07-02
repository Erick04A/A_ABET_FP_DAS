# Ingestion Service - Capa de Ingesta IoT

Este microservicio sirve como el endpoint de entrada para las lecturas de telemetría provenientes de los microcontroladores y sensores ESP32 del ecosistema AquaSmart.

## Características Principales
*   **Persistencia Temporal**: Almacena las lecturas de telemetría de forma cruda en **InfluxDB** (base de datos de series temporales) para análisis histórico.
*   **Detección de Anomalías**: Compara las lecturas en tiempo real contra los rangos seguros del acuario (obtenidos del `core_service` vía HTTP o usando umbrales de seguridad generales como fallback).
*   **Mensajería Asíncrona**: Si se detectan anomalías de temperatura, pH o compuestos nitrogenados, publica inmediatamente una alerta en la cola `aquasmart_alerts` de **RabbitMQ** para su procesamiento inmediato.

## Tecnologías Utilizadas
*   Python 3.10
*   FastAPI & Uvicorn
*   InfluxDB Client v2
*   Pika (Cliente AMQP para RabbitMQ)

## Endpoints Principales
*   `POST /telemetry`: Recibe la telemetría IoT del dispositivo (`ph`, `temp_c`, `ammonia`, `aquarium_id`).
