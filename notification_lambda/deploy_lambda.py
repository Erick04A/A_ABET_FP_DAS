import boto3
import zipfile
import os

LAMBDA_NAME = "notification_lambda"
ZIP_NAME = "lambda.zip"
ENDPOINT_URL = "http://localhost:4566"  # Puerto expuesto de LocalStack en el host

def package_lambda():
    print(f"Empaquetando handler.py en {ZIP_NAME}...")
    if os.path.exists(ZIP_NAME):
        os.remove(ZIP_NAME)
        
    with zipfile.ZipFile(ZIP_NAME, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write("handler.py", arcname="handler.py")
    print("Empaquetado listo.")

def deploy_to_localstack():
    # Leer el binario del zip
    with open(ZIP_NAME, 'rb') as f:
        zip_bytes = f.read()
        
    # Inicializar cliente de boto3 apuntando a LocalStack
    print(f"Conectando a LocalStack en {ENDPOINT_URL}...")
    client = boto3.client(
        'lambda',
        endpoint_url=ENDPOINT_URL,
        region_name='us-east-1',
        aws_access_key_id='mock_key',
        aws_secret_access_key='mock_secret'
    )
    
    try:
        # Intentar crear la función Lambda
        print("Desplegando función Lambda en LocalStack...")
        response = client.create_function(
            FunctionName=LAMBDA_NAME,
            Runtime='python3.10', # Compatible con la imagen de Python de LocalStack
            Role='arn:aws:iam::000000000000:role/lambda-role', # ARN mock requerido
            Handler='handler.lambda_handler',
            Code={'ZipFile': zip_bytes},
            Timeout=15,
            Environment={
                'Variables': {
                    'CORE_SERVICE_URL': 'http://core_service:8000' # Resuelve el contenedor de Core Service
                }
            }
        )
        print("¡Función Lambda 'notification_lambda' creada exitosamente!")
        
    except client.exceptions.ResourceConflictException:
        # Si la función ya existe, actualizar su código
        print("La función Lambda ya existe. Actualizando el código...")
        client.update_function_code(
            FunctionName=LAMBDA_NAME,
            ZipFile=zip_bytes
        )
        print("¡Código de la función Lambda 'notification_lambda' actualizado con éxito!")
        
    except Exception as e:
        print(f"Error durante el despliegue: {e}")

if __name__ == '__main__':
    package_lambda()
    deploy_to_localstack()
