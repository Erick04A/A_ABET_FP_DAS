import json
import os
import urllib.request
import urllib.error

CORE_SERVICE_URL = os.getenv("CORE_SERVICE_URL", "http://core_service:8000")

def get_treatment_recommendation(anomalies: list) -> list:
    recommendations = []
    for anomaly in anomalies:
        if "pH" in anomaly:
            if "actual=" in anomaly:
                try:
                    val = float(anomaly.split("actual=")[1].split(",")[0])
                    target = float(anomaly.split("objetivo=")[1])
                    if val < target:
                        recommendations.append(
                            "CRÍTICO - pH bajo: Añadir amortiguador de pH (bicarbonato de sodio) gradualmente. "
                            "Verificar si hay exceso de descomposición orgánica en el sustrato."
                        )
                    else:
                        recommendations.append(
                            "CRÍTICO - pH alto: Añadir turba al filtro o inyectar CO2 controlado. "
                            "Verificar si las rocas decorativas son alcalinas (calcáreas)."
                        )
                except:
                    recommendations.append("Ajustar pH con buffers comerciales adecuados.")
        elif "Temperatura" in anomaly:
            if "actual=" in anomaly:
                try:
                    val = float(anomaly.split("actual=")[1].split("°C")[0])
                    target = float(anomaly.split("objetivo=")[1].split("°C")[0])
                    if val < target:
                        recommendations.append(
                            "ALERTA - Temperatura baja: Verificar que el calefactor esté encendido "
                            "y calibrado. Aislar la pecera de corrientes de aire frío."
                        )
                    else:
                        recommendations.append(
                            "ALERTA - Temperatura alta: Apagar las luces del acuario temporalmente, "
                            "destapar la tapa para ventilación o encender ventiladores de enfriamiento IoT."
                        )
                except:
                    recommendations.append("Regular temperatura de la pecera.")
        elif "Amoníaco" in anomaly:
            recommendations.append(
                "¡PELIGRO EXTREMO - TOXICIDAD POR AMONÍACO!: Realizar cambio inmediato del 30% al 50% "
                "del agua. Añadir acondicionador declorador neutralizador y dosis doble de bacterias nitrificantes "
                "del ciclo de nitrógeno. Suspender alimentación por 48 horas."
            )
    return recommendations

def lambda_handler(event, context):
    print("\n--- INICIANDO EJECUCIÓN DE LAMBDA ---")
    print(f"Evento recibido: {json.dumps(event)}")
    
    try:
        # 1. Parsear el evento recibido del alert_bridge
        aquarium_id = event.get("aquarium_id")
        anomalies = event.get("anomalies", [])
        telemetry = event.get("telemetry", {})
        
        print(f"Pecera ID: {aquarium_id}")
        print(f"Lecturas Crudas: pH={telemetry.get('ph')}, Temp={telemetry.get('temp_c')}°C, Amoníaco={telemetry.get('ammonia')} ppm")
        
        # 2. Consultar Core Service vía HTTP usando urllib (nativo, sin dependencias externas)
        owner_email = "soporte@aquasmart.com"
        aquarium_name = f"Acuario #{aquarium_id}"
        fish_names = []
        
        try:
            req_url = f"{CORE_SERVICE_URL}/aquariums/{aquarium_id}"
            print(f"Consultando Core Service: {req_url}")
            req = urllib.request.Request(req_url, headers={"User-Agent": "LambdaFunction"})
            with urllib.request.urlopen(req, timeout=3) as response:
                if response.status == 200:
                    aq_info = json.loads(response.read().decode())
                    aquarium_name = aq_info.get("name", aquarium_name)
                    fish_list = aq_info.get("fish_list", [])
                    fish_names = [f.get("nickname") or f["species"]["common_name"] for f in fish_list]
                    user_id = aq_info.get("user_id")
                    
                    # Consultar información del dueño
                    user_url = f"{CORE_SERVICE_URL}/users/{user_id}"
                    user_req = urllib.request.Request(user_url, headers={"User-Agent": "LambdaFunction"})
                    with urllib.request.urlopen(user_req, timeout=3) as user_response:
                        if user_response.status == 200:
                            owner_email = json.loads(user_response.read().decode()).get("email", owner_email)
        except Exception as e:
            print(f"No se pudo consultar información del acuario/usuario vía HTTP: {e}")

        # 3. Calcular sugerencias de tratamiento
        treatment = get_treatment_recommendation(anomalies)

        # 4. Compilar resultado JSON
        report = {
            "aquarium_id": aquarium_id,
            "aquarium_name": aquarium_name,
            "owner_email": owner_email,
            "fish_in_risk": fish_names,
            "diagnostics": anomalies,
            "treatment_suggestions": treatment
        }
        
        print(">> REPORTE GENERADO CON ÉXITO:")
        print(json.dumps(report, indent=2))
        print("--- EJECUCIÓN DE LAMBDA FINALIZADA ---\n")
        
        return {
            "statusCode": 200,
            "body": report
        }
        
    except Exception as e:
        print(f"Error crítico en ejecución de Lambda: {e}")
        return {
            "statusCode": 500,
            "body": f"Error interno: {str(e)}"
        }
