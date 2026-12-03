# Crea las colecciones con sus reglas de validación (JSON Schema) y los índices.
from conexion import obtener_bd

db = obtener_bd()

# Se borran las colecciones para poder ejecutar el script varias veces.
for nombre in ["parcelas", "dispositivos", "mediciones"]:
    db.drop_collection(nombre)

# Colección parcelas
db.create_collection("parcelas", validator={
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["nombre", "ubicacion", "tipo_cultivo", "superficie_ha"],
        "properties": {
            "nombre": {"bsonType": "string"},
            "ubicacion": {
                "bsonType": "object",
                "required": ["type", "coordinates"],
                "properties": {
                    "type": {"enum": ["Point"]},
                    "coordinates": {"bsonType": "array", "minItems": 2, "maxItems": 2},
                },
            },
            "tipo_cultivo": {"bsonType": "string"},
            "superficie_ha": {"bsonType": ["double", "int"], "minimum": 0},
        },
    }
})

# Colección dispositivos
db.create_collection("dispositivos", validator={
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["parcela_id", "tipo_dispositivo", "modelo", "fecha_instalacion", "estado"],
        "properties": {
            "parcela_id": {"bsonType": "objectId"},
            "tipo_dispositivo": {"enum": ["Sensor_Suelo", "Estacion_Meteorologica"]},
            "modelo": {"bsonType": "string"},
            "fecha_instalacion": {"bsonType": "date"},
            "estado": {"enum": ["activo", "inactivo", "mantenimiento"]},
        },
    }
})

# Colección mediciones: un documento por dispositivo y por día.
# Solo se validan los campos comunes, "variables" queda libre porque
# cada tipo de sensor manda datos distintos.
db.create_collection("mediciones", validator={
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["parcela_id", "dispositivo_id", "fecha_inicio", "fecha_fin",
                     "cantidad_lecturas", "lecturas"],
        "properties": {
            "parcela_id": {"bsonType": "objectId"},
            "dispositivo_id": {"bsonType": "objectId"},
            "fecha_inicio": {"bsonType": "date"},
            "fecha_fin": {"bsonType": "date"},
            "cantidad_lecturas": {"bsonType": "int", "minimum": 0},
            "lecturas": {
                "bsonType": "array",
                "items": {
                    "bsonType": "object",
                    "required": ["timestamp", "variables"],
                    "properties": {
                        "timestamp": {"bsonType": "date"},
                        "variables": {"bsonType": "object"},
                    },
                },
            },
        },
    }
})

# Índices
db.dispositivos.create_index("parcela_id")
db.mediciones.create_index([("parcela_id", 1), ("fecha_inicio", 1)])
db.mediciones.create_index([("dispositivo_id", 1), ("fecha_inicio", 1)])

print("Colecciones creadas:", db.list_collection_names())
