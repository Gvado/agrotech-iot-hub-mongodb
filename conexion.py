# Conexión a la base de datos MongoDB.
from pymongo import MongoClient

URI = "mongodb://localhost:27017"
NOMBRE_BD = "agrotech"


def obtener_bd():
    cliente = MongoClient(URI)
    return cliente[NOMBRE_BD]
