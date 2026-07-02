# Alert Bridge - Puente de Eventos

Este servicio ligero funciona como un despachador y puente de eventos que conecta la cola física de mensajería con la arquitectura serverless de la aplicación.

## Características Principales
*   **Patrón de Desacoplamiento**: Consume los mensajes de alertas de la cola `aquasmart_alerts` en **RabbitMQ**.
*   **Puenteo de Invocación**: Transforma el evento consumido en una invocación de evento asíncrona hacia AWS Lambda (emulado localmente en **LocalStack**), utilizando el cliente oficial de AWS SDK (`boto3`).
*   **Cero Lógica de Negocio**: Su única responsabilidad es el transporte, ruteo y puenteo de eventos, garantizando que el sistema sea modular y desacoplado.

## Tecnologías Utilizadas
*   Python 3.10
*   Pika (Cliente RabbitMQ)
*   Boto3 (AWS SDK para Python)
