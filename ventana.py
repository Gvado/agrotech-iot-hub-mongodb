# Hub de IoT AgroTech - ventana hecha con Tkinter.
# Usa las mismas funciones de app.py que el menú de consola.
import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo.errors import WriteError

import app

TIPOS = ["Sensor_Suelo", "Estacion_Meteorologica"]
ESTADOS = ["activo", "inactivo", "mantenimiento"]

# Colores y fuente de la interfaz
VERDE = "#2f6b3b"
VERDE_OSCURO = "#24542e"
VERDE_CLARO = "#e3efe6"
FONDO = "#f4f6f4"
FILA_ALTERNA = "#f1f6f2"
FUENTE = "Segoe UI"


def aplicar_estilo(raiz):
    """Colores y fuentes de la ventana."""
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")  # tema que viene con Tkinter
    raiz.configure(bg=FONDO)

    estilo.configure(".", font=(FUENTE, 10), background=FONDO)
    estilo.configure("TNotebook", background=FONDO, borderwidth=0)
    estilo.configure("TNotebook.Tab", padding=(16, 6), font=(FUENTE, 10))
    estilo.map("TNotebook.Tab",
               background=[("selected", "white")],
               foreground=[("selected", VERDE)],
               padding=[("selected", (16, 6))])  # mismo tamaño que las otras pestañas
    estilo.configure("TLabelframe", background=FONDO)
    estilo.configure("TLabelframe.Label", font=(FUENTE, 10, "bold"), foreground=VERDE, background=FONDO)
    estilo.configure("TEntry", padding=4)
    estilo.configure("TCombobox", padding=4)
    estilo.map("TCombobox",  # listas de solo lectura con fondo blanco
               fieldbackground=[("readonly", "white")],
               selectbackground=[("readonly", "white")],
               selectforeground=[("readonly", "black")])
    estilo.configure("TButton", padding=(10, 5))

    # Botón verde para las acciones principales (crear, registrar, consultar)
    estilo.configure("Principal.TButton", background=VERDE, foreground="white", bordercolor=VERDE)
    estilo.map("Principal.TButton", background=[("active", VERDE_OSCURO)])

    # Tablas
    estilo.configure("Treeview", rowheight=26, fieldbackground="white", background="white")
    estilo.configure("Treeview.Heading", font=(FUENTE, 10, "bold"),
                     background=VERDE_CLARO, foreground="#17391e", relief="flat")
    estilo.map("Treeview", background=[("selected", VERDE)], foreground=[("selected", "white")])


class VentanaHub:
    def __init__(self, raiz):
        self.raiz = raiz
        raiz.title("Hub de IoT AgroTech - Grupo 6")
        raiz.geometry("980x620")
        aplicar_estilo(raiz)

        # Encabezado con el nombre del sistema
        encabezado = tk.Frame(raiz, bg=VERDE, padx=16, pady=10)
        encabezado.pack(fill="x")
        tk.Label(encabezado, text="Hub de IoT AgroTech", bg=VERDE, fg="white",
                 font=(FUENTE, 16, "bold")).pack(anchor="w")
        tk.Label(encabezado, text="Gestión de parcelas, dispositivos y mediciones - Grupo 6",
                 bg=VERDE, fg="#d5e8da", font=(FUENTE, 10)).pack(anchor="w")

        # Barra de estado: muestra si la última acción salió bien o mal.
        self.estado = tk.Label(raiz, text="Listo.", anchor="w", padx=12, pady=5,
                               bg="#e6eae7", font=(FUENTE, 9))
        self.estado.pack(fill="x", side="bottom")

        pestanias = ttk.Notebook(raiz)
        pestanias.pack(fill="both", expand=True, padx=12, pady=10)
        self.pestanias = pestanias

        self.crear_pestania_parcelas(pestanias)
        self.crear_pestania_dispositivos(pestanias)
        self.crear_pestania_lecturas(pestanias)
        self.crear_pestania_consultas(pestanias)

        self.refrescar_todo()

    # --- Utilidades ---

    def mostrar_ok(self, texto):
        self.estado.config(text=texto, fg="dark green")

    def mostrar_error(self, texto):
        self.estado.config(text=texto, fg="red")

    def ejecutar(self, accion):
        """Ejecuta la acción de un botón y, si falla, muestra el error abajo."""
        try:
            accion()
        except WriteError as e:
            self.mostrar_error("MongoDB rechazó los datos (validación): " + e.details.get("errmsg", ""))
        except ValueError as e:
            self.mostrar_error("Error: " + str(e))

    def campo(self, contenedor, etiqueta, fila, ancho=25):
        ttk.Label(contenedor, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=2)
        entrada = ttk.Entry(contenedor, width=ancho)
        entrada.grid(row=fila, column=1, sticky="w", pady=2)
        return entrada

    def tabla(self, contenedor, columnas):
        arbol = ttk.Treeview(contenedor, columns=columnas, show="headings", height=14)
        for col in columnas:
            arbol.heading(col, text=col)
            arbol.column(col, width=130)
        arbol.tag_configure("alterna", background=FILA_ALTERNA)
        return arbol

    def color_fila(self, numero):
        """Fondo distinto para las filas impares."""
        return ("alterna",) if numero % 2 else ()

    def id_seleccionado(self, arbol):
        seleccion = arbol.selection()
        if not seleccion:
            raise ValueError("Seleccioná una fila de la tabla")
        return ObjectId(seleccion[0])

    def refrescar_todo(self):
        # Diccionarios "texto visible -> _id" para las listas desplegables.
        self.parcelas = {p["nombre"]: p["_id"] for p in app.listar_parcelas()}
        nombres = {v: k for k, v in self.parcelas.items()}
        self.dispositivos = {
            f"{nombres.get(d['parcela_id'], '?')} - {d['tipo_dispositivo']} - {d['modelo']}": d["_id"]
            for d in app.listar_dispositivos()
        }
        for combo in (self.combo_parcela_disp, self.combo_parcela_consulta):
            combo["values"] = list(self.parcelas)
        self.combo_dispositivo["values"] = list(self.dispositivos)

        self.tabla_parcelas.delete(*self.tabla_parcelas.get_children())
        for i, p in enumerate(app.listar_parcelas()):
            self.tabla_parcelas.insert("", "end", iid=str(p["_id"]), tags=self.color_fila(i),
                                       values=(p["nombre"], p["tipo_cultivo"], p["superficie_ha"]))

        self.tabla_disp.delete(*self.tabla_disp.get_children())
        for i, d in enumerate(app.listar_dispositivos()):
            self.tabla_disp.insert("", "end", iid=str(d["_id"]), tags=self.color_fila(i),
                                   values=(nombres.get(d["parcela_id"], "?"), d["tipo_dispositivo"],
                                           d["modelo"], d["estado"]))

    # --- Pestaña Parcelas ---

    def crear_pestania_parcelas(self, pestanias):
        marco = ttk.Frame(pestanias, padding=10)
        pestanias.add(marco, text="Parcelas")

        self.tabla_parcelas = self.tabla(marco, ("Nombre", "Cultivo", "Superficie (ha)"))
        self.tabla_parcelas.grid(row=0, column=0, sticky="nsew")

        form = ttk.LabelFrame(marco, text="Nueva parcela / modificar", padding=10)
        form.grid(row=0, column=1, sticky="n", padx=10)
        self.p_nombre = self.campo(form, "Nombre", 0)
        self.p_long = self.campo(form, "Longitud", 1)
        self.p_lat = self.campo(form, "Latitud", 2)
        self.p_cultivo = self.campo(form, "Cultivo", 3)
        self.p_sup = self.campo(form, "Superficie (ha)", 4)

        ttk.Button(form, text="Crear parcela", style="Principal.TButton",
                   command=lambda: self.ejecutar(self.crear_parcela)).grid(row=5, columnspan=2, sticky="ew", pady=4)
        ttk.Button(form, text="Cambiar cultivo de la seleccionada",
                   command=lambda: self.ejecutar(self.cambiar_cultivo)).grid(row=6, columnspan=2, sticky="ew", pady=4)
        ttk.Button(form, text="Eliminar la seleccionada",
                   command=lambda: self.ejecutar(self.eliminar_parcela)).grid(row=7, columnspan=2, sticky="ew", pady=4)

    def crear_parcela(self):
        app.crear_parcela(self.p_nombre.get(), float(self.p_long.get()), float(self.p_lat.get()),
                          self.p_cultivo.get(), float(self.p_sup.get()))
        self.refrescar_todo()
        self.mostrar_ok("Parcela creada.")

    def cambiar_cultivo(self):
        app.actualizar_cultivo(self.id_seleccionado(self.tabla_parcelas), self.p_cultivo.get())
        self.refrescar_todo()
        self.mostrar_ok("Cultivo actualizado.")

    def eliminar_parcela(self):
        if app.eliminar_parcela(self.id_seleccionado(self.tabla_parcelas)):
            self.refrescar_todo()
            self.mostrar_ok("Parcela eliminada.")
        else:
            self.mostrar_error("No se puede eliminar: la parcela tiene dispositivos.")

    # --- Pestaña Dispositivos ---

    def crear_pestania_dispositivos(self, pestanias):
        marco = ttk.Frame(pestanias, padding=10)
        pestanias.add(marco, text="Dispositivos")

        self.tabla_disp = self.tabla(marco, ("Parcela", "Tipo", "Modelo", "Estado"))
        self.tabla_disp.column("Tipo", width=180)
        self.tabla_disp.grid(row=0, column=0, sticky="nsew")

        form = ttk.LabelFrame(marco, text="Nuevo dispositivo / modificar", padding=10)
        form.grid(row=0, column=1, sticky="n", padx=10)
        ttk.Label(form, text="Parcela").grid(row=0, column=0, sticky="w")
        self.combo_parcela_disp = ttk.Combobox(form, state="readonly", width=22)
        self.combo_parcela_disp.grid(row=0, column=1, pady=2)
        ttk.Label(form, text="Tipo").grid(row=1, column=0, sticky="w")
        self.combo_tipo = ttk.Combobox(form, values=TIPOS, state="readonly", width=22)
        self.combo_tipo.grid(row=1, column=1, pady=2)
        self.d_modelo = self.campo(form, "Modelo", 2)
        ttk.Button(form, text="Crear dispositivo", style="Principal.TButton",
                   command=lambda: self.ejecutar(self.crear_dispositivo)).grid(row=3, columnspan=2, sticky="ew", pady=4)

        ttk.Label(form, text="Nuevo estado").grid(row=4, column=0, sticky="w", pady=(12, 0))
        self.combo_estado = ttk.Combobox(form, values=ESTADOS, state="readonly", width=22)
        self.combo_estado.grid(row=4, column=1, pady=(12, 0))
        ttk.Button(form, text="Cambiar estado del seleccionado",
                   command=lambda: self.ejecutar(self.cambiar_estado)).grid(row=5, columnspan=2, sticky="ew", pady=4)
        ttk.Button(form, text="Eliminar el seleccionado",
                   command=lambda: self.ejecutar(self.eliminar_dispositivo)).grid(row=6, columnspan=2, sticky="ew", pady=4)

    def crear_dispositivo(self):
        if not self.combo_parcela_disp.get():
            raise ValueError("Elegí una parcela")
        app.crear_dispositivo(self.parcelas[self.combo_parcela_disp.get()],
                              self.combo_tipo.get(), self.d_modelo.get())
        self.refrescar_todo()
        self.mostrar_ok("Dispositivo creado.")

    def cambiar_estado(self):
        app.cambiar_estado(self.id_seleccionado(self.tabla_disp), self.combo_estado.get())
        self.refrescar_todo()
        self.mostrar_ok("Estado actualizado.")

    def eliminar_dispositivo(self):
        app.eliminar_dispositivo(self.id_seleccionado(self.tabla_disp))
        self.refrescar_todo()
        self.mostrar_ok("Dispositivo y sus mediciones eliminados.")

    # --- Pestaña Registrar lectura ---

    def crear_pestania_lecturas(self, pestanias):
        marco = ttk.Frame(pestanias, padding=10)
        pestanias.add(marco, text="Registrar lectura")

        ttk.Label(marco, text="Dispositivo").grid(row=0, column=0, sticky="w")
        self.combo_dispositivo = ttk.Combobox(marco, state="readonly", width=50)
        self.combo_dispositivo.grid(row=0, column=1, sticky="w", pady=4)
        ttk.Label(marco, text="Variables\n(una por línea:\nnombre=valor)").grid(row=1, column=0, sticky="nw")
        self.texto_variables = tk.Text(marco, width=40, height=8, font=("Consolas", 10),
                                       relief="solid", borderwidth=1, padx=6, pady=4)
        self.texto_variables.grid(row=1, column=1, sticky="w", pady=4)
        ttk.Button(marco, text="Registrar lectura", style="Principal.TButton",
                   command=lambda: self.ejecutar(self.registrar_lectura)).grid(row=2, column=1, sticky="w", pady=4)

    def registrar_lectura(self):
        if not self.combo_dispositivo.get():
            raise ValueError("Elegí un dispositivo")
        variables = {}
        for linea in self.texto_variables.get("1.0", "end").splitlines():
            if linea.strip():
                nombre, valor = linea.split("=")
                variables[nombre.strip()] = float(valor)
        app.registrar_lectura(self.dispositivos[self.combo_dispositivo.get()], variables)
        self.mostrar_ok("Lectura registrada.")

    # --- Pestaña Consultas ---

    def crear_pestania_consultas(self, pestanias):
        marco = ttk.Frame(pestanias, padding=10)
        pestanias.add(marco, text="Consultas")

        filtros = ttk.Frame(marco)
        filtros.pack(fill="x")
        ttk.Label(filtros, text="Parcela").pack(side="left")
        self.combo_parcela_consulta = ttk.Combobox(filtros, state="readonly", width=20)
        self.combo_parcela_consulta.pack(side="left", padx=4)
        ttk.Label(filtros, text="Desde").pack(side="left")
        self.c_desde = ttk.Entry(filtros, width=11)
        self.c_desde.insert(0, "2026-10-20")
        self.c_desde.pack(side="left", padx=4)
        ttk.Label(filtros, text="Hasta").pack(side="left")
        self.c_hasta = ttk.Entry(filtros, width=11)
        self.c_hasta.insert(0, "2026-10-26")
        self.c_hasta.pack(side="left", padx=4)
        ttk.Button(filtros, text="Consulta 1: resumen diario", style="Principal.TButton",
                   command=lambda: self.ejecutar(self.consulta_resumen)).pack(side="left", padx=4)
        ttk.Button(filtros, text="Consulta 2: reporte", style="Principal.TButton",
                   command=lambda: self.ejecutar(self.consulta_reporte)).pack(side="left", padx=4)

        self.tabla_resultado = ttk.Treeview(marco, show="headings", height=16)
        self.tabla_resultado.tag_configure("alterna", background=FILA_ALTERNA)
        self.tabla_resultado.pack(fill="both", expand=True, pady=(12, 0))

    def leer_filtros(self):
        if not self.combo_parcela_consulta.get():
            raise ValueError("Elegí una parcela")
        desde = datetime.strptime(self.c_desde.get(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        hasta = datetime.strptime(self.c_hasta.get(), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return self.parcelas[self.combo_parcela_consulta.get()], desde, hasta + timedelta(days=1)

    def mostrar_resultado(self, columnas, filas):
        tabla = self.tabla_resultado
        tabla.delete(*tabla.get_children())
        tabla["columns"] = columnas
        for col in columnas:
            tabla.heading(col, text=col)
            tabla.column(col, width=140)
        for i, fila in enumerate(filas):
            tabla.insert("", "end", values=fila, tags=self.color_fila(i))

    def consulta_resumen(self):
        parcela_id, desde, hasta = self.leer_filtros()
        filas = []
        for dia in app.resumen_diario(parcela_id, desde, hasta):
            filas.append((dia["_id"]["fecha"],
                          round(dia["promedio_humedad_suelo"] or 0, 1),
                          dia["max_temperatura_suelo"] or 0,
                          dia["min_temperatura_suelo"] or 0,
                          round(dia["promedio_precipitacion"] or 0, 2),
                          dia["total_lecturas"]))
        self.mostrar_resultado(("Fecha", "Humedad prom.", "Temp. máx.", "Temp. mín.",
                                "Precip. prom.", "Lecturas"), filas)
        self.mostrar_ok(f"Consulta 1: {len(filas)} días.")

    def consulta_reporte(self):
        parcela_id, desde, _ = self.leer_filtros()
        filas = []
        for r in app.reporte_parcela(parcela_id, desde):
            filas.append((f"{r['fecha_inicio']:%Y-%m-%d}", r["parcela"], r["tipo_cultivo"],
                          r["dispositivo"], r["modelo_dispositivo"], r["cantidad_lecturas"]))
        self.mostrar_resultado(("Fecha", "Parcela", "Cultivo", "Dispositivo", "Modelo", "Lecturas"), filas)
        self.mostrar_ok(f"Consulta 2: {len(filas)} registros.")


if __name__ == "__main__":
    raiz = tk.Tk()
    VentanaHub(raiz)
    raiz.mainloop()
