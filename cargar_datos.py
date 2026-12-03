# Carga datos de prueba: 3 parcelas, 5 dispositivos y 7 días de lecturas
# cada 30 minutos para cada dispositivo activo.
import random
from datetime import datetime, timedelta, timezone

from conexion import obtener_bd

db = obtener_bd()
random.seed(6)  # misma semilla = mismos datos cada vez que se ejecuta

db.parcelas.delete_many({})
db.dispositivos.delete_many({})
db.mediciones.delete_many({})

# --- Parcelas ---
parcelas = [
    {"nombre": "Parcela Norte 1", "ubicacion": {"type": "Point", "coordinates": [-56.95, -34.32]},
     "tipo_cultivo": "Soja", "superficie_ha": 12.5},
    {"nombre": "Parcela Sur 2", "ubicacion": {"type": "Point", "coordinates": [-56.90, -34.40]},
     "tipo_cultivo": "Trigo", "superficie_ha": 20.0},
    {"nombre": "Parcela Este 3", "ubicacion": {"type": "Point", "coordinates": [-56.80, -34.35]},
     "tipo_cultivo": "Maíz", "superficie_ha": 8.0},
]
ids_parcelas = db.parcelas.insert_many(parcelas).inserted_ids

# --- Dispositivos ---
inicio = datetime(2026, 10, 20, tzinfo=timezone.utc)
dispositivos = [
    {"parcela_id": ids_parcelas[0], "tipo_dispositivo": "Sensor_Suelo", "modelo": "SoilX-200",
     "fecha_instalacion": inicio - timedelta(days=60), "estado": "activo"},
    {"parcela_id": ids_parcelas[0], "tipo_dispositivo": "Estacion_Meteorologica", "modelo": "MeteoPro-5",
     "fecha_instalacion": inicio - timedelta(days=60), "estado": "activo"},
    {"parcela_id": ids_parcelas[1], "tipo_dispositivo": "Sensor_Suelo", "modelo": "SoilX-200",
     "fecha_instalacion": inicio - timedelta(days=30), "estado": "activo"},
    {"parcela_id": ids_parcelas[1], "tipo_dispositivo": "Sensor_Suelo", "modelo": "SoilX-100",
     "fecha_instalacion": inicio - timedelta(days=90), "estado": "mantenimiento"},
    {"parcela_id": ids_parcelas[2], "tipo_dispositivo": "Estacion_Meteorologica", "modelo": "MeteoPro-5",
     "fecha_instalacion": inicio - timedelta(days=15), "estado": "activo"},
]
ids_dispositivos = db.dispositivos.insert_many(dispositivos).inserted_ids


def generar_variables(tipo):
    """Devuelve valores al azar según el tipo de dispositivo."""
    if tipo == "Sensor_Suelo":
        return {
            "humedad_suelo": round(random.uniform(20, 40), 1),
            "temperatura_suelo": round(random.uniform(12, 24), 1),
        }
    return {
        "temperatura_aire": round(random.uniform(10, 28), 1),
        "humedad_aire": random.randint(40, 90),
        "presion": random.randint(1005, 1020),
        "viento_velocidad": round(random.uniform(0, 30), 1),
        "precipitacion": round(random.choice([0, 0, 0, random.uniform(0, 8)]), 1),
    }


# --- Mediciones: un documento (bucket) por dispositivo y por día ---
buckets = []
for disp, disp_id in zip(dispositivos, ids_dispositivos):
    if disp["estado"] != "activo":
        continue  # el dispositivo en mantenimiento no envía lecturas
    for dia in range(7):
        comienzo_dia = inicio + timedelta(days=dia)
        lecturas = []
        for media_hora in range(48):
            lecturas.append({
                "timestamp": comienzo_dia + timedelta(minutes=30 * media_hora),
                "variables": generar_variables(disp["tipo_dispositivo"]),
            })
        buckets.append({
            "parcela_id": disp["parcela_id"],
            "dispositivo_id": disp_id,
            "fecha_inicio": lecturas[0]["timestamp"],
            "fecha_fin": lecturas[-1]["timestamp"],
            "cantidad_lecturas": len(lecturas),
            "lecturas": lecturas,
        })

# Se insertan todos los documentos juntos
db.mediciones.insert_many(buckets)

print("Parcelas:", db.parcelas.count_documents({}))
print("Dispositivos:", db.dispositivos.count_documents({}))
print("Documentos de mediciones:", db.mediciones.count_documents({}))
total = sum(b["cantidad_lecturas"] for b in buckets)
print("Lecturas totales:", total)
