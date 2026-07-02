# Notification Lambda - Capa Serverless (AWS Lambda)

Esta carpeta contiene la definición, código y scripts de despliegue de la función serverless de AquaSmart.

## Características Principales
*   **Serverless Nativo**: La función no está corriendo de forma persistente (24/7), sino que es instanciada e invocada dinámicamente ante la llegada de alertas mediante **LocalStack**.
*   **Diagnóstico Automatizado**: El handler parsea las anomalías de la telemetría, consulta al `core_service` vía HTTP DNS (`http://core_service:8000`) para conocer los peces que residen en la pecera afectada y genera sugerencias de tratamiento del agua a la medida del biotipo del acuario.

## Tecnologías Utilizadas
*   Python 3.10 / 3.11 Runtime
*   Boto3 Client (en la máquina host para despliegues)
*   Librerías nativas de Python (`urllib.request`, `json`, `os`) para mantener el paquete de la Lambda extremadamente ligero y libre de dependencias externas.

## Archivos Incluidos
*   `handler.py`: Código fuente de la Lambda. Define el punto de entrada estándar `lambda_handler(event, context)`.
*   `deploy_lambda.py`: Script de automatización en Python que comprime el handler en un archivo `.zip` y lo publica/actualiza en el endpoint de LocalStack.
*   `requirements.txt`: Archivo de requisitos informativos (vacío ya que usa paquetes estándar).
