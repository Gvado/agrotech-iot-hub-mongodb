# AgroTech IoT Hub — MongoDB NoSQL Data System

A Python & MongoDB application designed to manage agricultural plots, IoT monitoring devices, and high-frequency sensor telemetry using NoSQL data modeling best practices.

Built with **Python 3**, **PyMongo**, **MongoDB 8.0**, and a **Tkinter** desktop GUI (plus a full CLI alternative).

---

## Key Features & Data Modeling

* **Schema Validation (`JSON Schema`):** Collection-level validation rules enforced directly in MongoDB for `parcelas` (plots with GeoJSON `Point` coordinates), `dispositivos` (devices with strict enum states), and `mediciones` (telemetry buckets).
* **Bucket Pattern for Time-Series Data:** Instead of storing one document per sensor reading, measurements are grouped into daily per-device buckets (`mediciones`), updating arrays and metadata atomically using `$push`, `$inc`, `$min`, `$max`, and `upsert=True`.
* **Compound Indexing:** Indexes on `dispositivos(parcela_id)` and `mediciones(parcela_id, fecha_inicio)` / `mediciones(dispositivo_id, fecha_inicio)` to optimize range queries and aggregations.
* **Aggregation Pipelines:**
  * **Daily Plot Summary:** Computes daily average soil moisture, min/max soil temperature, average precipitation, and reading counts (`$match` → `$unwind` → `$group` → `$sort`).
  * **Cross-Collection Plot Report:** Joins telemetry buckets with plot and device metadata (`$match` → `$lookup` → `$unwind` → `$project` → `$sort`).
* **Dual Interface:** Desktop GUI built with `Tkinter` (`ventana.py`) and an interactive console menu (`app.py`) sharing the same data-access layer.

---

## Tech Stack

* **Language:** Python 3.10+
* **Database:** MongoDB Community Server 8.0 (`pymongo`)
* **GUI:** Tkinter (`ttk`)

---

## Project Structure

| File | Description |
|---|---|
| `conexion.py` | MongoDB client connection helper (`mongodb://localhost:27017`, DB `agrotech`) |
| `crear_esquema.py` | Drops/recreates collections with `$jsonSchema` validators and compound indexes |
| `cargar_datos.py` | Seeds deterministic sample data (3 plots, 5 devices, 28 daily buckets / 1,344 readings) |
| `app.py` | Core CRUD operations, reading ingestion, Aggregation Pipelines, and CLI menu |
| `ventana.py` | Tkinter desktop application consuming `app.py` |
| `capturas/` | Application screenshots (GUI, CLI, and schema validation) |

---

## Getting Started

### Prerequisites
1. **Python 3.10+**
2. **MongoDB Community Server 8.0** running locally on `localhost:27017`
3. **PyMongo:**
   ```bash
   pip install pymongo
   ```

### Setup & Run
Run the scripts in order from the project root:

```bash
# 1. Create collections, JSON Schema validators, and indexes
python crear_esquema.py

# 2. Seed sample plots, devices, and 7 days of sensor readings
python cargar_datos.py

# 3. Launch the Desktop GUI
python ventana.py

# Or launch the CLI menu instead
python app.py
```

> **Note:** Both `crear_esquema.py` and `cargar_datos.py` are idempotent and reset the database to a clean sample state.

---

## Screenshots

| Desktop GUI — Daily Summary | Aggregation Pipeline (`$lookup`) | Schema Validation |
|---|---|---|
| ![GUI Daily Summary](capturas/09_ventana_consulta1.png) | ![Lookup Report](capturas/10_ventana_consulta2.png) | ![JSON Schema Validation](capturas/05_validacion_json_schema.png) |