import os
import json
import time
from datetime import datetime
from fastapi import FastAPI, HTTPException, status
import requests
import pika
from pydantic import BaseModel
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

app = FastAPI(title="AquaSmart Ingestion Service", version="1.0")

# Configuración de InfluxDB
INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "aquasmart_secret_token_12345")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "aquasmart_org")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "telemetry_bucket")

# Configuración de RabbitMQ y Core Service URL
RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
CORE_SERVICE_URL = os.getenv("CORE_SERVICE_URL", "http://localhost:8001")

# Inicializar clientes de InfluxDB con reintentos
influx_client = None
write_api = None
influx_connected = False
influx_retries = 15

print("Intentando conectar a InfluxDB...")
while not influx_connected and influx_retries > 0:
    try:
        # El cliente no valida la conexión de inmediato, así que probamos ejecutando un ping rápido
        temp_client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
        temp_client.ping()
        
        influx_client = temp_client
        write_api = influx_client.write_api(write_options=SYNCHRONOUS)
        influx_connected = True
        print("InfluxDB conectado exitosamente.")
    except Exception as e:
        influx_retries -= 1
        print(f"Esperando a InfluxDB... Reintentos restantes: {influx_retries}. Error: {e}")
        time.sleep(3)

if not influx_connected:
    print("ADVERTENCIA: No se pudo establecer conexión con InfluxDB. Las escrituras fallarán.")

class TelemetryPayload(BaseModel):
    aquarium_id: int
    ph: float
    temp_c: float
    ammonia: float # en ppm (partes por millón)

def send_rabbitmq_alert(alert_msg: dict):
    try:
        parameters = pika.URLParameters(RABBITMQ_URL)
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()
        channel.queue_declare(queue='aquasmart_alerts', durable=True)
        
        channel.basic_publish(
            exchange='',
            routing_key='aquasmart_alerts',
            body=json.dumps(alert_msg),
            properties=pika.BasicProperties(
                delivery_mode=2, # hacer persistente el mensaje
            )
        )
        connection.close()
        print(f"Alerta enviada a RabbitMQ: {alert_msg}")
    except Exception as e:
        print(f"Error enviando mensaje a RabbitMQ: {e}")

@app.get("/health")
def health():
    return {"status": "healthy", "service": "ingestion_service"}

@app.post("/telemetry", status_code=status.HTTP_201_CREATED)
def post_telemetry(payload: TelemetryPayload):
    # 1. Guardar en InfluxDB (Serie Temporal)
    if write_api:
        try:
            point = Point("water_conditions") \
                .tag("aquarium_id", str(payload.aquarium_id)) \
                .field("ph", payload.ph) \
                .field("temp_c", payload.temp_c) \
                .field("ammonia", payload.ammonia) \
                .time(datetime.utcnow())
            write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
            print(f"Telemetría registrada en InfluxDB para pecera {payload.aquarium_id}")
        except Exception as e:
            print(f"Error escribiendo en InfluxDB: {e}")
    else:
        print("InfluxDB no disponible. Omitiendo escritura física.")

    # 2. Consultar umbrales ideales de la pecera desde core_service
    # Valores por defecto de emergencia si el servicio transaccional está inalcanzable
    target_ph = 7.0
    target_temp = 24.0
    target_ammonia = 0.0
    
    try:
        response = requests.get(f"{CORE_SERVICE_URL}/aquariums/{payload.aquarium_id}", timeout=2)
        if response.status_code == 200:
            aq_data = response.json()
            target_ph = aq_data.get("target_ph", 7.0)
            target_temp = aq_data.get("target_temp_c", 24.0)
            target_ammonia = aq_data.get("target_ammonia", 0.0)
            print(f"Rangos objetivos obtenidos de Core Service: pH={target_ph}, Temp={target_temp}°C")
    except Exception as e:
        print(f"Core Service inalcanzable ({e}). Usando umbrales generales de seguridad.")

    # 3. Comprobar anomalías críticas
    anomalies = []
    
    # pH: tolerar +/- 0.8 unidades respecto al target
    if abs(payload.ph - target_ph) > 0.8:
        anomalies.append(f"pH fuera de rango: actual={payload.ph}, objetivo={target_ph}")
        
    # Temperatura: tolerar +/- 3.0°C respecto al target
    if abs(payload.temp_c - target_temp) > 3.0:
        anomalies.append(f"Temperatura fuera de rango: actual={payload.temp_c}°C, objetivo={target_temp}°C")
        
    # Amoníaco: no debe superar 0.05 ppm (pico tóxico)
    if payload.ammonia > 0.05:
        anomalies.append(f"Compuestos nitrogenados letales: Amoníaco={payload.ammonia} ppm (límite seguro: 0.05 ppm)")

    # 4. Si hay anomalías, publicar alerta en RabbitMQ
    if anomalies:
        alert_msg = {
            "aquarium_id": payload.aquarium_id,
            "anomalies": anomalies,
            "telemetry": {
                "ph": payload.ph,
                "temp_c": payload.temp_c,
                "ammonia": payload.ammonia
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        send_rabbitmq_alert(alert_msg)
        return {
            "status": "warning", 
            "detail": "Telemetría guardada. Anomalías detectadas y enviadas a procesamiento.", 
            "anomalies": anomalies
        }

    return {"status": "ok", "detail": "Telemetría guardada y parámetros estables."}
