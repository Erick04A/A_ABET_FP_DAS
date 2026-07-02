import os
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import HTMLResponse
import httpx

app = FastAPI(
    title="AquaSmart API Gateway",
    version="1.0",
    description="Gateway centralizado de exposición y federación de microservicios de AquaSmart",
    docs_url=None, # Usar nuestro Swagger personalizado en light mode
    redoc_url=None
)

CORE_SERVICE_URL = os.getenv("CORE_SERVICE_URL", "http://core_service:8000")
INGESTION_SERVICE_URL = os.getenv("INGESTION_SERVICE_URL", "http://ingestion_service:8000")

# --- ENRUTAMIENTO Y REENVÍO ASÍNCRONO ---
async def forward_request(url: str, request: Request) -> Response:
    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)
    
    async with httpx.AsyncClient() as client:
        try:
            req = client.build_request(
                method=request.method,
                url=url,
                headers=headers,
                params=request.query_params,
                content=body
            )
            res = await client.send(req)
            return Response(
                content=res.content,
                status_code=res.status_code,
                headers=dict(res.headers)
            )
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Error en comunicación con microservicio destino: {exc}"
            )

@app.api_route("/api/v1/core/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def route_core(path: str, request: Request):
    target_url = f"{CORE_SERVICE_URL}/{path}"
    return await forward_request(target_url, request)

@app.api_route("/api/v1/telemetry/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def route_telemetry(path: str, request: Request):
    target_url = f"{INGESTION_SERVICE_URL}/{path}"
    return await forward_request(target_url, request)

# --- FEDERACIÓN DINÁMICA DE APIS ---
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
        
    merged_paths = {}
    merged_components = {"schemas": {}}
    
    try:
        with httpx.Client() as client:
            res_core = client.get(f"{CORE_SERVICE_URL}/openapi.json", timeout=2.0)
            if res_core.status_code == 200:
                core_spec = res_core.json()
                for path, operations in core_spec.get("paths", {}).items():
                    merged_paths[f"/api/v1/core{path}"] = operations
                schemas = core_spec.get("components", {}).get("schemas", {})
                merged_components["schemas"].update(schemas)
    except Exception as e:
        print(f"Error cargando spec de core_service en OpenAPI: {e}")

    try:
        with httpx.Client() as client:
            res_ingest = client.get(f"{INGESTION_SERVICE_URL}/openapi.json", timeout=2.0)
            if res_ingest.status_code == 200:
                ingest_spec = res_ingest.json()
                for path, operations in ingest_spec.get("paths", {}).items():
                    if path != "/health":
                        merged_paths[f"/api/v1/telemetry{path}"] = operations
                schemas = ingest_spec.get("components", {}).get("schemas", {})
                merged_components["schemas"].update(schemas)
    except Exception as e:
        print(f"Error cargando spec de ingestion_service en OpenAPI: {e}")

    merged_paths["/health"] = {
        "get": {
            "summary": "Gateway Health",
            "operationId": "gateway_health",
            "responses": {
                "200": {
                    "description": "Successful Response",
                    "content": {
                        "application/json": {
                            "schema": {}
                        }
                    }
                }
            }
        }
    }

    app.openapi_schema = {
        "openapi": "3.1.0",
        "info": {
            "title": "Ecosistema AquaSmart - API Consolidada",
            "version": "1.0.0",
            "description": "Especificación expuesta y federada dinámicamente por el API Gateway."
        },
        "paths": merged_paths,
        "components": merged_components
    }
    return app.openapi_schema

app.openapi = custom_openapi

# --- SWAGGER UI EN MODO CLARO PREMIUM (CRISTALINO Y ESTILO 3D INTERACTIVO) ---
@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
async def custom_swagger_ui():
    html_content = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>AquaSmart Developer Portal</title>
        <link rel="icon" type="image/png" href="https://img.icons8.com/color/48/aquarium.png">
        <link rel="stylesheet" type="text/css" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        
        <style>
            /* Fondo Claro Cristalino */
            body {
                background: linear-gradient(135deg, #f0fdfa 0%, #e0f2fe 100%) !important; /* Degradado de agua limpia */
                color: #0f172a !important; /* Azul oscuro para texto */
                font-family: 'Outfit', sans-serif !important;
                margin: 0;
            }

            /* Contenedor del Swagger */
            .swagger-ui {
                font-family: 'Outfit', sans-serif !important;
                background: transparent !important;
                padding-bottom: 50px;
            }

            /* Barra de Encabezado Superior */
            .swagger-ui .topbar {
                background: linear-gradient(135deg, #0284c7 0%, #06b6d4 100%) !important; /* Gradiente de agua turquesa */
                box-shadow: 0 4px 15px rgba(2, 132, 199, 0.2) !important;
                padding: 15px 0 !important;
                border-bottom: 1px solid rgba(255, 255, 255, 0.2) !important;
            }
            .swagger-ui .topbar a {
                color: #ffffff !important;
                font-weight: 700 !important;
                font-size: 1.3em !important;
                display: flex;
                align-items: center;
                gap: 10px;
                text-decoration: none;
            }
            .swagger-ui .topbar a::before {
                content: "";
                display: inline-block;
                width: 30px;
                height: 30px;
                background: url('https://img.icons8.com/color/48/aquarium.png') no-repeat center/contain;
            }

            /* Información General (Título y Descripción) */
            .swagger-ui .info {
                margin: 40px 0 20px 0 !important;
                background: rgba(255, 255, 255, 0.75) !important;
                border: 1px solid rgba(2, 132, 199, 0.15) !important;
                border-radius: 20px !important;
                padding: 30px !important;
                backdrop-filter: blur(12px) !important;
                box-shadow: 0 10px 30px rgba(2, 132, 199, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.8) !important; /* Efecto 3D de relieve interno */
            }
            .swagger-ui .info .title {
                color: #0369a1 !important; /* Azul océano oscuro */
                font-size: 2.2em !important;
                font-weight: 700 !important;
            }
            .swagger-ui .info p, .swagger-ui .info li, .swagger-ui .info td {
                color: #334155 !important;
                font-size: 1.05em !important;
                line-height: 1.6 !important;
            }

            /* Cajas de Operación de Endpoints - Efecto de Tarjeta 3D Elevada */
            .swagger-ui .opblock {
                border-radius: 16px !important;
                border: 1px solid rgba(2, 132, 199, 0.1) !important;
                background: rgba(255, 255, 255, 0.8) !important;
                box-shadow: 0 6px 18px rgba(2, 132, 199, 0.05), inset 0 1px 0 rgba(255, 255, 255, 0.9) !important;
                margin-bottom: 18px !important;
                overflow: hidden !important;
                transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
            }
            
            /* Efecto hover 3D */
            .swagger-ui .opblock:hover {
                transform: translateY(-4px) !important; /* Elevación física */
                box-shadow: 0 15px 35px rgba(2, 132, 199, 0.12), inset 0 1px 0 rgba(255, 255, 255, 1) !important;
                border-color: rgba(2, 132, 199, 0.3) !important;
            }

            /* GET - Azul Claro Cristalino */
            .swagger-ui .opblock.opblock-get {
                background: rgba(224, 242, 254, 0.5) !important; /* Azul agua suave */
                border-color: rgba(14, 165, 233, 0.2) !important;
            }
            .swagger-ui .opblock.opblock-get .opblock-summary-method {
                background: linear-gradient(135deg, #0ea5e9 0%, #0284c7 100%) !important;
                border-radius: 8px !important;
                color: #ffffff !important;
                font-weight: 700 !important;
                box-shadow: 0 2px 5px rgba(14, 165, 233, 0.3) !important;
            }
            
            /* POST - Verde Menta Suave */
            .swagger-ui .opblock.opblock-post {
                background: rgba(240, 253, 244, 0.6) !important;
                border-color: rgba(34, 197, 94, 0.2) !important;
            }
            .swagger-ui .opblock.opblock-post .opblock-summary-method {
                background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%) !important;
                border-radius: 8px !important;
                color: #ffffff !important;
                font-weight: 700 !important;
                box-shadow: 0 2px 5px rgba(34, 197, 94, 0.3) !important;
            }

            /* Rutas de Endpoints (Texto Oscuro para Alto Contraste) */
            .swagger-ui .opblock .opblock-summary-path {
                color: #0f172a !important;
                font-weight: 600 !important;
                font-size: 1.1em !important;
            }
            .swagger-ui .opblock .opblock-summary-description {
                color: #475569 !important;
            }

            /* Secciones internas al expandir (Contenido) */
            .swagger-ui .opblock-body {
                background: rgba(255, 255, 255, 0.95) !important;
                border-top: 1px solid rgba(2, 132, 199, 0.08) !important;
                padding: 24px !important;
            }
            .swagger-ui .tabli button {
                color: #0284c7 !important;
                font-weight: 600 !important;
            }
            
            /* Parámetros */
            .swagger-ui .opblock-section-header h4 {
                color: #0369a1 !important;
                font-weight: 600 !important;
            }
            .swagger-ui table thead tr td, .swagger-ui table thead tr th {
                color: #0f172a !important;
                border-bottom: 2px solid rgba(2, 132, 199, 0.15) !important;
                font-weight: 600 !important;
            }
            .swagger-ui .parameter__name {
                color: #1e293b !important;
                font-weight: 600 !important;
            }

            /* Botones Ejecutar con relieve 3D */
            .swagger-ui .btn.try-out__btn {
                background: linear-gradient(180deg, #06b6d4 0%, #0891b2 100%) !important;
                color: #ffffff !important;
                border: none !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
                box-shadow: 0 4px 0 #067c97, 0 6px 15px rgba(6, 182, 212, 0.25) !important; /* Relieve 3D inferior */
                transition: all 0.15s ease !important;
            }
            .swagger-ui .btn.try-out__btn:hover {
                transform: translateY(1px) !important;
                box-shadow: 0 3px 0 #067c97, 0 4px 10px rgba(6, 182, 212, 0.2) !important;
            }
            .swagger-ui .btn.try-out__btn:active {
                transform: translateY(4px) !important;
                box-shadow: none !important; /* Hundido al presionar */
            }

            .swagger-ui .btn.execute {
                background: linear-gradient(180deg, #10b981 0%, #059669 100%) !important;
                color: #ffffff !important;
                border: none !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
                box-shadow: 0 4px 0 #047857, 0 6px 15px rgba(16, 185, 129, 0.25) !important;
                transition: all 0.15s ease !important;
            }
            .swagger-ui .btn.execute:hover {
                transform: translateY(1px) !important;
                box-shadow: 0 3px 0 #047857, 0 4px 10px rgba(16, 185, 129, 0.2) !important;
            }
            .swagger-ui .btn.execute:active {
                transform: translateY(4px) !important;
                box-shadow: none !important;
            }

            /* Entradas de Datos */
            .swagger-ui input[type=text], .swagger-ui textarea {
                background: #ffffff !important;
                border: 1px solid rgba(2, 132, 199, 0.2) !important;
                color: #0f172a !important;
                border-radius: 8px !important;
                padding: 10px !important;
                box-shadow: inset 0 2px 4px rgba(0,0,0,0.03) !important;
            }
            .swagger-ui input[type=text]:focus, .swagger-ui textarea:focus {
                border-color: #06b6d4 !important;
                outline: none !important;
                box-shadow: 0 0 8px rgba(6, 182, 212, 0.25), inset 0 2px 4px rgba(0,0,0,0.03) !important;
            }

            /* Respuestas de Consultas */
            .swagger-ui .responses-table {
                background: rgba(255, 255, 255, 0.7) !important;
                border-radius: 12px !important;
                border: 1px solid rgba(2, 132, 199, 0.1) !important;
            }
            .swagger-ui .response-col_status {
                color: #059669 !important;
                font-weight: bold !important;
            }
            .swagger-ui pre.microsite, .swagger-ui pre {
                background: #0f172a !important; /* Panel oscuro solo para JSONs de salida para legibilidad técnica */
                border: 1px solid rgba(255, 255, 255, 0.05) !important;
                border-radius: 12px !important;
                color: #38bdf8 !important; /* Texto cian de datos */
                padding: 15px !important;
                box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1) !important;
            }

            /* Sección de Esquemas (Modelos de datos) */
            .swagger-ui .schemes-title {
                color: #0369a1 !important;
                font-weight: 700 !important;
            }
            .swagger-ui section.models {
                border: 1px solid rgba(2, 132, 199, 0.15) !important;
                background-color: rgba(255, 255, 255, 0.7) !important;
                border-radius: 20px !important;
                margin-top: 40px !important;
                box-shadow: 0 8px 25px rgba(2, 132, 199, 0.04) !important;
            }
            .swagger-ui section.models.is-open h4 {
                border-bottom: 1px solid rgba(2, 132, 199, 0.1) !important;
                color: #0369a1 !important;
                padding: 15px 20px !important;
            }
            .swagger-ui .model-container {
                background-color: rgba(255, 255, 255, 0.8) !important;
                margin: 10px 15px !important;
                border-radius: 12px !important;
                border: 1px solid rgba(2, 132, 199, 0.08) !important;
                box-shadow: 0 2px 8px rgba(0,0,0,0.02) !important;
            }
            .swagger-ui .model-title {
                color: #0284c7 !important;
            }
            .swagger-ui .model {
                color: #334155 !important;
            }

            /* Scrollbar Personalizado */
            ::-webkit-scrollbar {
                width: 10px;
            }
            ::-webkit-scrollbar-track {
                background: #f0fdfb;
            }
            ::-webkit-scrollbar-thumb {
                background: #cbd5e1;
                border-radius: 5px;
            }
            ::-webkit-scrollbar-thumb:hover {
                background: #0284c7;
            }
        </style>
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js"></script>
        <script>
            window.onload = function() {
                const ui = SwaggerUIBundle({
                    url: "/openapi.json",
                    dom_id: '#swagger-ui',
                    deepLinking: true,
                    presets: [
                        SwaggerUIBundle.presets.apis,
                        SwaggerUIBundle.presets.standalone
                    ],
                    plugins: [
                        SwaggerUIBundle.plugins.DownloadUrl
                    ],
                    layout: "BaseLayout",
                    defaultModelsExpandDepth: 1,
                    defaultModelExpandDepth: 1
                });
                window.ui = ui;
            };
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)
