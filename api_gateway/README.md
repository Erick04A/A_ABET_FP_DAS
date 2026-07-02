# API Gateway - Puerta de Entrada Centralizada

Este componente actúa como la única puerta de entrada expuesta externamente (puerto `8000`), encargándose del enrutamiento reverso de todas las peticiones entrantes del cliente hacia los microservicios correspondientes del ecosistema AquaSmart.

## Características Principales
*   **Enrutamiento Reverso**: Redirige dinámicamente las llamadas del cliente hacia `core_service` e `ingestion_service` utilizando rutas prefijadas (`/api/v1/core/*`, `/api/v1/telemetry/*`).
*   **Federación de OpenAPI**: Consulta las especificaciones OpenAPI individuales de los microservicios en su arranque, fusiona sus esquemas y rutas, y genera una consola **Swagger UI** unificada.
*   **Diseño Premium Light Mode**: Sirve una plantilla HTML personalizada para Swagger UI que incorpora fuentes de Google (Outfit), sombras de elevación 3D en las tarjetas de rutas y botones de interacción interactivos con relieve.

## Tecnologías Utilizadas
*   Python 3.10
*   FastAPI & Uvicorn
*   HTTPX (Cliente asíncrono para proxy de peticiones)
