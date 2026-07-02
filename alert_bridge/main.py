import os
import json
import time
import pika
import boto3

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
LOCALSTACK_URL = os.getenv("LOCALSTACK_URL", "http://localhost:4566")

def get_lambda_client():
    # Inicializar cliente de boto3 para LocalStack
    return boto3.client(
        'lambda',
        endpoint_url=LOCALSTACK_URL,
        region_name='us-east-1',
        aws_access_key_id='mock_key',
        aws_secret_access_key='mock_secret'
    )

def callback(ch, method, properties, body):
    print(f"\n[Bridge] Mensaje recibido de RabbitMQ: {body.decode()}")
    try:
        # 1. Conectar a LocalStack Lambda Client
        lambda_client = get_lambda_client()
        
        # 2. Invocar la Lambda de forma asíncrona (Event)
        print("[Bridge] Invocando función Lambda 'notification_lambda' en LocalStack...")
        response = lambda_client.invoke(
            FunctionName='notification_lambda',
            InvocationType='Event', # Invocación asíncrona por evento
            Payload=body
        )
        
        # 3. Registrar invocación y respuesta
        status_code = response.get('StatusCode')
        print(f"[Bridge] Invocación enviada exitosamente. Código de respuesta LocalStack: {status_code}")
        
        # Confirmar recepción a RabbitMQ
        ch.basic_ack(delivery_tag=method.delivery_tag)
        
    except Exception as e:
        print(f"[Bridge] Error invocando la función Lambda: {e}")
        # Re-encolar el mensaje en caso de error
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)

def main():
    print("[Bridge] Iniciando Alert Bridge...")
    
    # 1. Esperar conexión a RabbitMQ
    connection = None
    rabbitmq_retries = 50
    while not connection and rabbitmq_retries > 0:
        try:
            parameters = pika.URLParameters(RABBITMQ_URL)
            connection = pika.BlockingConnection(parameters)
        except Exception as e:
            rabbitmq_retries -= 1
            print(f"[Bridge] Esperando RabbitMQ... Reintentos restantes: {rabbitmq_retries}. Error: {repr(e)}")
            time.sleep(5)
            
    if not connection:
        raise Exception("[Bridge] No se pudo conectar a RabbitMQ.")

    # 2. Esperar que LocalStack esté listo
    localstack_ready = False
    localstack_retries = 15
    print("[Bridge] Esperando a que LocalStack Lambda esté listo...")
    while not localstack_ready and localstack_retries > 0:
        try:
            client = get_lambda_client()
            # Un simple list_functions para verificar conectividad
            client.list_functions()
            localstack_ready = True
            print("[Bridge] LocalStack Lambda está disponible.")
        except Exception as e:
            localstack_retries -= 1
            print(f"[Bridge] LocalStack no responde... Reintentos restantes: {localstack_retries}")
            time.sleep(3)

    if not localstack_ready:
        print("[Bridge] ADVERTENCIA: LocalStack no responde. Las invocaciones fallarán hasta que se despliegue la Lambda.")

    channel = connection.channel()
    channel.queue_declare(queue='aquasmart_alerts', durable=True)
    
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='aquasmart_alerts', on_message_callback=callback)
    
    print("[Bridge] Escuchando eventos en la cola 'aquasmart_alerts' y puenteando a Lambda. Presiona Ctrl+C para salir.")
    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("[Bridge] Deteniendo Bridge...")
        channel.stop_consuming()
        connection.close()

if __name__ == '__main__':
    main()
