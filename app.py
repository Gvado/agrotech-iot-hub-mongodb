# Hub de IoT AgroTech - funciones del sistema y menú de consola.
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from bson.errors import InvalidId
from pymongo.errors import WriteError

from conexion import obtener_bd

db = obtener_bd()


# --- Parcelas ---

def crear_parcela(nombre, longitud, latitud, tipo_cultivo, superficie_ha):
    parcela = {
        "nombre": nombre,
        "ubicacion": {"type": "Point", "coordinates": [longitud, latitud]},
        "tipo_cultivo": tipo_cultivo,
        "superficie_ha": superficie_ha,
    }
    return db.parcelas.insert_one(parcela).inserted_id


def listar_parcelas():
    return list(db.parcelas.find({}, {"nombre": 1, "tipo_cultivo": 1, "superficie_ha": 1}))


def actualizar_cultivo(parcela_id, nuevo_cultivo):
    resultado = db.parcelas.update_one({"_id": parcela_id}, {"$set": {"tipo_cultivo": nuevo_cultivo}})
    return resultado.modified_count


def eliminar_parcela(parcela_id):
    # No se permite borrar una parcela que todavía tiene dispositivos asociados.
    if db.dispositivos.count_documents({"parcela_id": parcela_id}) > 0:
        return False
    db.mediciones.delete_many({"parcela_id": parcela_id})
    return db.parcelas.delete_one({"_id": parcela_id}).deleted_count == 1


# --- Dispositivos ---

def crear_dispositivo(parcela_id, tipo_dispositivo, modelo):
    if db.parcelas.count_documents({"_id": parcela_id}) == 0:
        raise ValueError("La parcela no existe")
    dispositivo = {
        "parcela_id": parcela_id,
        "tipo_dispositivo": tipo_dispositivo,
        "modelo": modelo,
        "fecha_instalacion": datetime.now(timezone.utc),
        "estado": "activo",
    }
    return db.dispositivos.insert_one(dispositivo).inserted_id


def listar_dispositivos(parcela_id=None):
    filtro = {} if parcela_id is None else {"parcela_id": parcela_id}
    return list(db.dispositivos.find(filtro))


def cambiar_estado(dispositivo_id, estado):
    resultado = db.dispositivos.update_one({"_id": dispositivo_id}, {"$set": {"estado": estado}})
    return resultado.modified_count


def eliminar_dispositivo(dispositivo_id):
    db.mediciones.delete_many({"dispositivo_id": dispositivo_id})
    return db.dispositivos.delete_one({"_id": dispositivo_id}).deleted_count == 1


# --- Registro de lecturas ---

def registrar_lectura(dispositivo_id, variables, momento=None):
    """Agrega la lectura al documento del día del dispositivo (si no existe, se crea)."""
    dispositivo = db.dispositivos.find_one({"_id": dispositivo_id})
    if dispositivo is None:
        raise ValueError("El dispositivo no existe")
    if dispositivo["estado"] != "activo":
        raise ValueError("El dispositivo no está activo")

    momento = momento or datetime.now(timezone.utc)
    comienzo_dia = momento.replace(hour=0, minute=0, second=0, microsecond=0)
    fin_dia = comienzo_dia + timedelta(days=1)

    db.mediciones.update_one(
        {"dispositivo_id": dispositivo_id,
         "fecha_inicio": {"$gte": comienzo_dia, "$lt": fin_dia}},
        {
            "$push": {"lecturas": {"timestamp": momento, "variables": variables}},
            "$inc": {"cantidad_lecturas": 1},
            "$min": {"fecha_inicio": momento},
            "$max": {"fecha_fin": momento},
            "$set": {"parcela_id": dispositivo["parcela_id"]},
        },
        upsert=True,
    )


# --- Consultas (Aggregation Pipeline) ---

def resumen_diario(parcela_id, desde, hasta):
    """Consulta 1: promedios, máximos y mínimos por día de una parcela."""
    pipeline = [
        {"$match": {"parcela_id": parcela_id,
                    "fecha_inicio": {"$gte": desde},
                    "fecha_fin": {"$lte": hasta}}},
        {"$unwind": "$lecturas"},
        {"$group": {
            "_id": {"fecha": {"$dateToString": {"format": "%Y-%m-%d", "date": "$lecturas.timestamp"}}},
            "promedio_humedad_suelo": {"$avg": "$lecturas.variables.humedad_suelo"},
            "max_temperatura_suelo": {"$max": "$lecturas.variables.temperatura_suelo"},
            "min_temperatura_suelo": {"$min": "$lecturas.variables.temperatura_suelo"},
            "promedio_precipitacion": {"$avg": "$lecturas.variables.precipitacion"},
            "total_lecturas": {"$sum": 1},
        }},
        {"$sort": {"_id.fecha": 1}},
    ]
    return list(db.mediciones.aggregate(pipeline))


def reporte_parcela(parcela_id, desde):
    """Consulta 2: mediciones de una parcela con los datos de la parcela y del dispositivo."""
    pipeline = [
        {"$match": {"parcela_id": parcela_id, "fecha_inicio": {"$gte": desde}}},
        {"$lookup": {"from": "parcelas", "localField": "parcela_id",
                     "foreignField": "_id", "as": "info_parcela"}},
        {"$lookup": {"from": "dispositivos", "localField": "dispositivo_id",
                     "foreignField": "_id", "as": "info_dispositivo"}},
        {"$unwind": "$info_parcela"},
        {"$unwind": "$info_dispositivo"},
        {"$project": {
            "_id": 1,
            "parcela": "$info_parcela.nombre",
            "tipo_cultivo": "$info_parcela.tipo_cultivo",
            "dispositivo": "$info_dispositivo.tipo_dispositivo",
            "modelo_dispositivo": "$info_dispositivo.modelo",
            "fecha_inicio": 1,
            "fecha_fin": 1,
            "cantidad_lecturas": 1,
        }},
        {"$sort": {"fecha_inicio": 1}},
    ]
    return list(db.mediciones.aggregate(pipeline))


# --- Menú de consola ---

def pedir_id(mensaje):
    try:
        return ObjectId(input(mensaje).strip())
    except InvalidId:
        print("  ID inválido.")
        return None


def pedir_fecha(mensaje):
    texto = input(mensaje + " (AAAA-MM-DD): ").strip()
    return datetime.strptime(texto, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def mostrar_parcelas():
    print("\n  ID                        | Nombre            | Cultivo | Ha")
    for p in listar_parcelas():
        print(f"  {p['_id']} | {p['nombre']:<17} | {p['tipo_cultivo']:<7} | {p['superficie_ha']}")


def mostrar_dispositivos():
    print("\n  ID                        | Tipo                   | Modelo     | Estado")
    for d in listar_dispositivos():
        print(f"  {d['_id']} | {d['tipo_dispositivo']:<22} | {d['modelo']:<10} | {d['estado']}")


def menu():
    opciones = """
===== Hub de IoT AgroTech =====
 1. Listar parcelas
 2. Crear parcela
 3. Cambiar cultivo de una parcela
 4. Eliminar parcela
 5. Listar dispositivos
 6. Crear dispositivo
 7. Cambiar estado de un dispositivo
 8. Eliminar dispositivo
 9. Registrar lectura de un dispositivo
10. Resumen diario de una parcela (Consulta 1)
11. Reporte de parcela con dispositivos (Consulta 2)
 0. Salir"""
    while True:
        print(opciones)
        opcion = input("Opción: ").strip()
        try:
            if opcion == "1":
                mostrar_parcelas()
            elif opcion == "2":
                nuevo = crear_parcela(input("  Nombre: "), float(input("  Longitud: ")),
                                      float(input("  Latitud: ")), input("  Cultivo: "),
                                      float(input("  Superficie (ha): ")))
                print("  Parcela creada con ID", nuevo)
            elif opcion == "3":
                pid = pedir_id("  ID de la parcela: ")
                if pid:
                    print("  Modificadas:", actualizar_cultivo(pid, input("  Nuevo cultivo: ")))
            elif opcion == "4":
                pid = pedir_id("  ID de la parcela: ")
                if pid:
                    print("  Eliminada." if eliminar_parcela(pid)
                          else "  No se puede eliminar: tiene dispositivos o no existe.")
            elif opcion == "5":
                mostrar_dispositivos()
            elif opcion == "6":
                pid = pedir_id("  ID de la parcela: ")
                if pid:
                    tipo = input("  Tipo (Sensor_Suelo / Estacion_Meteorologica): ").strip()
                    print("  Dispositivo creado con ID", crear_dispositivo(pid, tipo, input("  Modelo: ")))
            elif opcion == "7":
                did = pedir_id("  ID del dispositivo: ")
                if did:
                    estado = input("  Estado (activo / inactivo / mantenimiento): ").strip()
                    print("  Modificados:", cambiar_estado(did, estado))
            elif opcion == "8":
                did = pedir_id("  ID del dispositivo: ")
                if did:
                    print("  Eliminado." if eliminar_dispositivo(did) else "  No existe.")
            elif opcion == "9":
                did = pedir_id("  ID del dispositivo: ")
                if did:
                    variables = {}
                    print("  Ingresá las variables (nombre=valor), línea vacía para terminar:")
                    while True:
                        linea = input("    ").strip()
                        if not linea:
                            break
                        nombre, valor = linea.split("=")
                        variables[nombre.strip()] = float(valor)
                    registrar_lectura(did, variables)
                    print("  Lectura registrada.")
            elif opcion == "10":
                pid = pedir_id("  ID de la parcela: ")
                if pid:
                    desde = pedir_fecha("  Desde")
                    hasta = pedir_fecha("  Hasta") + timedelta(days=1)
                    for dia in resumen_diario(pid, desde, hasta):
                        print(f"  {dia['_id']['fecha']}  humedad prom: {dia['promedio_humedad_suelo'] or 0:5.1f}"
                              f"  temp máx: {dia['max_temperatura_suelo'] or 0:5.1f}"
                              f"  temp mín: {dia['min_temperatura_suelo'] or 0:5.1f}"
                              f"  lecturas: {dia['total_lecturas']}")
            elif opcion == "11":
                pid = pedir_id("  ID de la parcela: ")
                if pid:
                    for r in reporte_parcela(pid, pedir_fecha("  Desde")):
                        print(f"  {r['fecha_inicio']:%Y-%m-%d}  {r['parcela']} ({r['tipo_cultivo']})"
                              f"  {r['dispositivo']} {r['modelo_dispositivo']}  lecturas: {r['cantidad_lecturas']}")
            elif opcion == "0":
                break
            else:
                print("  Opción inválida.")
        except WriteError as e:
            # El documento no cumple las reglas de validación de la colección.
            print("  MongoDB rechazó los datos (validación):", e.details.get("errmsg"))
        except ValueError as e:
            print("  Error:", e)


if __name__ == "__main__":
    menu()
