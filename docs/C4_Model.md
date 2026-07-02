# Modelo C4 - Ecosistema AquaSmart

Este documento presenta la arquitectura del sistema **AquaSmart** organizada en los niveles de abstracción del Modelo C4 utilizando diagramas de Mermaid interactivos.

---

## 1. Nivel 1: Diagrama de Contexto del Sistema

Muestra cómo los usuarios principales (Dueño de Pecera y Administrador) interactúan con el sistema **AquaSmart** y cómo este colabora con componentes externos (Dispositivos IoT ESP32 y el Servidor de Correo).

```mermaid
graph TD
    User1["Dueño de Pecera (Usuario)"] -- "Monitorea acuario y recibe alertas" --> AS["Ecosistema AquaSmart"]
    Admin["Administrador (Soporte)"] -- "Gestiona catálogo global de especies" --> AS
    ESP32["Dispositivos IoT ESP32 (Sensores)"] -- "Envían telemetrías crudas (pH, Temp)" --> AS
    AS -- "Envía alertas por correo" --> SMTP["Servidor de Correo (SMTP Externo)"]

    style User1 fill:#1F77B4,stroke:#0A3055,stroke-width:2px,color:#FFFFFF
    style Admin fill:#1F77B4,stroke:#0A3055,stroke-width:2px,color:#FFFFFF
    style ESP32 fill:#FF7F0E,stroke:#B25900,stroke-width:2px,color:#FFFFFF
    style SMTP fill:#9467BD,stroke:#663399,stroke-width:2px,color:#FFFFFF
    style AS fill:#2CA02C,stroke:#1A5F1A,stroke-width:3px,color:#FFFFFF
```

---

## 2. Nivel 2: Diagrama de Contenedores

Muestra el desglose de los contenedores Docker del ecosistema, las tecnologías de persistencia híbrida (PostgreSQL, InfluxDB, Redis), el middleware de integración y la separación de responsabilidades lógicas.

```mermaid
graph TB
    subgraph Cliente ["Capa Cliente"]
        App["App Móvil / Web"]
        Sensors["Dispositivo ESP32 (IoT)"]
    end

    subgraph Ecosistema ["Ecosistema AquaSmart (Docker Compose)"]
        Gateway["API Gateway (FastAPI)"]
        
        Core["Core Service (FastAPI Backend)"]
        Ingestion["Ingestion Service (FastAPI Ingest)"]
        
        Redis["Caché Redis (Caché In-Memory)"]
        Postgres[("Base Relacional PostgreSQL")]
        Influx[("Base Series Temporales InfluxDB")]
        
        Broker["Broker RabbitMQ (Gestor de Colas)"]
        Lambda["Notification Lambda (Worker Serverless)"]
    end

    App -- "Consultas HTTP REST" --> Gateway
    Sensors -- "Envía Lecturas HTTPS" --> Gateway
    
    Gateway -- "Ruta /api/v1/core/*" --> Core
    Gateway -- "Ruta /api/v1/telemetry/*" --> Ingestion
    
    Core -- "Lee/Escribe Catálogo y Usuarios" --> Postgres
    Core -- "Caché de Compatibilidad y Consultas" --> Redis
    
    Ingestion -- "Consulta rangos seguros de acuario" --> Core
    Ingestion -- "Registra mediciones crudas" --> Influx
    Ingestion -- "Publica anomalías críticas" --> Broker
    
    Broker -- "Despacha eventos asíncronos" --> Lambda
    Lambda -- "Consulta peces en riesgo" --> Core
    Lambda -- "Simula envío" --> SMTP["Servidor SMTP"]

    style Gateway fill:#17BECF,stroke:#0B5B66,stroke-width:2px,color:#FFFFFF
    style Core fill:#2CA02C,stroke:#1A5F1A,stroke-width:2px,color:#FFFFFF
    style Ingestion fill:#2CA02C,stroke:#1A5F1A,stroke-width:2px,color:#FFFFFF
    style Lambda fill:#9467BD,stroke:#663399,stroke-width:2px,color:#FFFFFF
    style Broker fill:#FF7F0E,stroke:#B25900,stroke-width:2px,color:#FFFFFF
    style Postgres fill:#D62728,stroke:#8B0000,stroke-width:2px,color:#FFFFFF
    style Influx fill:#D62728,stroke:#8B0000,stroke-width:2px,color:#FFFFFF
    style Redis fill:#E377C2,stroke:#8C2D6D,stroke-width:2px,color:#FFFFFF
```

---

## 3. Nivel 3: Diagrama de Componentes (Core Service)

Muestra los bloques de código y patrones de diseño utilizados dentro del contenedor `core_service`.

```mermaid
graph LR
    subgraph CoreService ["Contenedor: Core Service"]
        API["Controlador de API (main.py)"]
        DB["Session Manager (database.py)"]
        Models["Modelos ORM (models.py)"]
        
        subgraph MotorComp ["Motor de Compatibilidad (compatibility.py)"]
            Validator["CompatibilityValidator"]
            Strat1["WaterParameterStrategy"]
            Strat2["AggressionStrategy"]
        end
    end

    API -- "Inyecta Sesión DB" --> DB
    DB -- "Mapea tablas" --> Models
    API -- "Valida adición de peces" --> Validator
    Validator -- "Aplica Reglas de Parámetros" --> Strat1
    Validator -- "Aplica Reglas de Agresividad" --> Strat2
    Models -- "Persiste" --> Postgres[(PostgreSQL)]

    style API fill:#2CA02C,stroke:#1A5F1A,stroke-width:2px,color:#FFFFFF
    style Validator fill:#FF7F0E,stroke:#B25900,stroke-width:2px,color:#FFFFFF
    style Strat1 fill:#BCBD22,stroke:#7D7E14,stroke-width:2px,color:#FFFFFF
    style Strat2 fill:#BCBD22,stroke:#7D7E14,stroke-width:2px,color:#FFFFFF
```
