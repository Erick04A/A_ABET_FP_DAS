import urllib.request
import json
import sys
import os

def publish():
    print("=== SWAGGERHUB AUTO-PUBLISHER ===")
    
    # Intentar obtener las credenciales de variables de entorno o entrada del usuario
    api_key = os.getenv("SWAGGERHUB_API_KEY")
    owner = os.getenv("SWAGGERHUB_OWNER")
    api_name = os.getenv("SWAGGERHUB_API_NAME", "aquasmart-ecosistema-api")
    
    if not api_key:
        api_key = input("Ingresa tu SwaggerHub API Key (búscala en Settings > API Keys): ").strip()
    if not owner:
        owner = input("Ingresa tu SwaggerHub Username/Organization (Owner): ").strip()
        
    if not api_key or not owner:
        print("Error: API Key y Owner son obligatorios para publicar.")
        sys.exit(1)
        
    spec_path = "Swagger_Specs.json"
    if not os.path.exists(spec_path):
        # Intentar ruta alternativa
        spec_path = os.path.join("docs", "Swagger_Specs.json")
        if not os.path.exists(spec_path):
            print("Error: No se encontró el archivo Swagger_Specs.json.")
            sys.exit(1)
            
    print(f"Leyendo especificación desde {spec_path}...")
    with open(spec_path, "r", encoding="utf-8") as f:
        spec_data = json.load(f)
        
    version = spec_data.get("info", {}).get("version", "1.0.0")
    
    # Endpoint de la API de Registro de SwaggerHub
    url = f"https://api.swaggerhub.com/apis/{owner}/{api_name}?version={version}&isPrivate=false"
    
    print(f"Publicando en: https://app.swaggerhub.com/apis/{owner}/{api_name}/{version}")
    
    req = urllib.request.Request(
        url,
        data=json.dumps(spec_data).encode("utf-8"),
        headers={
            "Authorization": api_key,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            resp_data = response.read().decode()
            try:
                res_body = json.loads(resp_data)
            except:
                res_body = resp_data
            print("\n¡Publicación Exitosa!")
            print(f"Tu API ya está disponible en:")
            print(f"👉 https://app.swaggerhub.com/apis/{owner}/{api_name}/{version}")
    except urllib.error.HTTPError as e:
        print(f"\nError de SwaggerHub (Código {e.code}): {e.reason}")
        print(e.read().decode())
    except Exception as e:
        print(f"\nError inesperado: {e}")

if __name__ == '__main__':
    publish()
