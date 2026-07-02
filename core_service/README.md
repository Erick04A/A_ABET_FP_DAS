# Core Service - Capa Transaccional

Este microservicio se encarga de la gestión transaccional de usuarios, acuarios (peceras), catálogo de especies y registro de peces de AquaSmart.

## Características Principales
*   **Persistencia Relacional**: Interactúa con **PostgreSQL** mediante SQLAlchemy ORM.
*   **Caché Distribuida (Cache-Aside)**: Almacena en **Redis** el catálogo de especies biológicas para optimizar el rendimiento de las lecturas y reducir la latencia de consultas frecuentes.
*   **Validación Biológica de Especies**: Implementa el patrón de diseño de comportamiento **Strategy** (OOP) en Python para validar las compatibilidades físicas (pH, Temperatura) y comportamentales (agresividad) antes de permitir que un pez se una a un acuario.

## Tecnologías Utilizadas
*   Python 3.10
*   FastAPI & Uvicorn
*   SQLAlchemy & Psycopg2
*   Redis Client

## Endpoints Principales
*   `POST /users`: Registro de usuarios.
*   `GET /users/{id}`: Información de perfil de usuario.
*   `POST /aquariums`: Registro de nuevas peceras.
*   `GET /aquariums/{id}`: Detalle de pecera y lista de peces que contiene.
*   `GET /species`: Consulta el catálogo de especies (consumo optimizado en caché).
*   `POST /fish`: Registro y asignación de un pez a un acuario (con validación de compatibilidad).
*   `POST /compatibility/check`: Simulación e inferencia de compatibilidad biológica.
