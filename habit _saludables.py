import os
import sqlite3
from datetime import datetime, date, timedelta
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import traceback


class HabitosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Hábitos saludables (versión SQL)")

        base_dir = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
        self.db_path = os.path.join(base_dir, 'habitos.db')

        # Conectar y crear tablas
        self.inicializar_base_datos()

        self.persona_activa = None
        self._build_ui()
        self.actualizar_combo_personas()
        if self.persona_activa:
            self.combo_persona.set(self.persona_activa)
        self.actualizar_lista_habitos()
        self.actualizar_progreso()

        # Cerrar conexión al salir
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # -----------------------------
    #   BASE DE DATOS
    # -----------------------------
    def inicializar_base_datos(self):
        try:
            self.conn = sqlite3.connect(self.db_path, timeout=10)
            self.cursor = self.conn.cursor()
            self.cursor.execute("PRAGMA foreign_keys = ON")

            # Crear tablas
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS personas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT UNIQUE NOT NULL,
                    edad INTEGER,
                    genero TEXT
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS habitos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    persona_id INTEGER,
                    nombre TEXT,
                    fecha_creacion TEXT,
                    total_completados INTEGER DEFAULT 0,
                    racha_actual INTEGER DEFAULT 0,
                    mejor_racha INTEGER DEFAULT 0,
                    FOREIGN KEY(persona_id) REFERENCES personas(id) ON DELETE CASCADE
                )
            ''')
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS registros (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    habito_id INTEGER,
                    fecha TEXT,
                    FOREIGN KEY(habito_id) REFERENCES habitos(id) ON DELETE CASCADE
                )
            ''')
            self.conn.commit()
        except Exception as e:
            messagebox.showerror("Error BD", f"No se pudo inicializar la base de datos:\n{e}")
            traceback.print_exc()

    # -----------------------------
    #   INTERFAZ GRÁFICA
    # -----------------------------
    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.grid(sticky=(tk.N, tk.S, tk.E, tk.W))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # --- Personas ---
        frame_persona = ttk.LabelFrame(main_frame, text="Persona", padding=10)
        frame_persona.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

        ttk.Label(frame_persona, text="Seleccionar persona:").grid(row=0, column=0)
        self.combo_persona = ttk.Combobox(frame_persona, state="readonly", width=30)
        self.combo_persona.grid(row=0, column=1, padx=5)
        self.combo_persona.bind("<<ComboboxSelected>>", self.cambiar_persona)
        ttk.Button(frame_persona, text="➕ Nueva Persona", command=self.agregar_persona).grid(row=0, column=2)

        # --- Hábitos ---
        frame_habitos = ttk.LabelFrame(main_frame, text="Hábitos", padding=10)
        frame_habitos.grid(row=1, column=0, sticky=(tk.N, tk.S, tk.E, tk.W), padx=(0, 10))
        main_frame.columnconfigure(0, weight=1)

        self.lista_habitos = tk.Listbox(frame_habitos, height=10, width=60)
        self.lista_habitos.grid(row=0, column=0, sticky=(tk.W, tk.E))
        scrollbar = ttk.Scrollbar(frame_habitos, orient=tk.VERTICAL, command=self.lista_habitos.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.lista_habitos['yscrollcommand'] = scrollbar.set

        # --- Botones de hábitos ---
        botones_habitos = ttk.Frame(main_frame)
        botones_habitos.grid(row=1, column=1, sticky=(tk.N), padx=(0, 10))
        ttk.Button(botones_habitos, text="➕ Agregar hábito", command=self.agregar_habito).grid(row=0, column=0, pady=2)
        ttk.Button(botones_habitos, text="✅ Marcar completado", command=self.registrar_habito_completado).grid(row=1, column=0, pady=2)
        ttk.Button(botones_habitos, text="🗑️ Eliminar hábito", command=self.eliminar_habito).grid(row=2, column=0, pady=2)
        ttk.Button(botones_habitos, text="🖨️ Imprimir hábitos", command=self.imprimir_habitos).grid(row=3, column=0, pady=2)
        ttk.Button(botones_habitos, text="🔍 Consultar hábito", command=self.consultar_habito).grid(row=4, column=0, pady=2)

        # --- Progreso ---
        frame_progreso = ttk.LabelFrame(main_frame, text="Progreso", padding=10)
        frame_progreso.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        self.label_progreso = ttk.Label(frame_progreso, text="")
        self.label_progreso.grid(row=0, column=0)

    # -----------------------------
    #   PERSONAS
    # -----------------------------
    def agregar_persona(self):
        try:
            nombre = simpledialog.askstring("Nombre", "Nombre de la persona:")
            if not nombre:
                return

            self.cursor.execute("SELECT id FROM personas WHERE nombre = ?", (nombre,))
            if self.cursor.fetchone():
                messagebox.showerror("Error", "La persona ya existe.")
                return

            edad = simpledialog.askinteger("Edad", f"Edad de {nombre}:")
            genero = simpledialog.askstring("Género", f"Género de {nombre} (Opcional):")

            self.cursor.execute(
                "INSERT INTO personas (nombre, edad, genero) VALUES (?, ?, ?)",
                (nombre, edad, genero),
            )
            self.conn.commit()

            self.persona_activa = nombre
            self.actualizar_combo_personas()
            self.combo_persona.set(nombre)
            self.actualizar_lista_habitos()
            self.actualizar_progreso()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo agregar la persona:\n{e}")
            traceback.print_exc()

    def actualizar_combo_personas(self):
        try:
            self.cursor.execute("SELECT nombre FROM personas ORDER BY nombre")
            nombres = [row[0] for row in self.cursor.fetchall()]
            self.combo_persona["values"] = nombres

            if self.persona_activa and self.persona_activa in nombres:
                self.combo_persona.set(self.persona_activa)
            elif nombres and not self.persona_activa:
                self.persona_activa = nombres[0]
                self.combo_persona.set(self.persona_activa)
        except Exception as e:
            messagebox.showerror("Error BD", f"Error al leer personas:\n{e}")
            traceback.print_exc()

    def cambiar_persona(self, event=None):
        self.persona_activa = self.combo_persona.get()
        self.actualizar_lista_habitos()
        self.actualizar_progreso()

    # -----------------------------
    #   HÁBITOS
    # -----------------------------
    def agregar_habito(self):
        try:
            if not self.persona_activa:
                messagebox.showerror("Error", "Seleccione una persona primero.")
                return

            nombre_habito = simpledialog.askstring("Nuevo hábito", "Nombre del hábito:")
            if not nombre_habito:
                return

            self.cursor.execute("SELECT id FROM personas WHERE nombre = ?", (self.persona_activa,))
            persona_id = self.cursor.fetchone()[0]

            self.cursor.execute("SELECT id FROM habitos WHERE persona_id = ? AND nombre = ?", (persona_id, nombre_habito))
            if self.cursor.fetchone():
                messagebox.showerror("Error", "El hábito ya existe para esta persona.")
                return

            self.cursor.execute(
                "INSERT INTO habitos (persona_id, nombre, fecha_creacion) VALUES (?, ?, ?)",
                (persona_id, nombre_habito, datetime.now().isoformat()),
            )
            self.conn.commit()
            self.actualizar_lista_habitos()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo agregar el hábito:\n{e}")
            traceback.print_exc()

    def eliminar_habito(self):
        try:
            sel = self.lista_habitos.curselection()
            if not sel:
                messagebox.showerror("Error", "Seleccione un hábito para eliminar.")
                return

            idx = sel[0]
            habito_nombre = self.lista_habitos.get(idx).split(" — ")[0]

            self.cursor.execute(
                """
                SELECT h.id FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                WHERE p.nombre = ? AND h.nombre = ?
                """,
                (self.persona_activa, habito_nombre),
            )
            habito = self.cursor.fetchone()
            if not habito:
                messagebox.showerror("Error", "Hábito no encontrado.")
                return

            self.cursor.execute("DELETE FROM registros WHERE habito_id = ?", (habito[0],))
            self.cursor.execute("DELETE FROM habitos WHERE id = ?", (habito[0],))
            self.conn.commit()

            self.actualizar_lista_habitos()
            self.actualizar_progreso()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo eliminar el hábito:\n{e}")
            traceback.print_exc()

    def actualizar_lista_habitos(self):
        try:
            self.lista_habitos.delete(0, tk.END)
            if not self.persona_activa:
                return

            self.cursor.execute(
                """
                SELECT h.nombre, h.total_completados, h.racha_actual, h.mejor_racha
                FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                WHERE p.nombre = ?
                ORDER BY h.id
                """,
                (self.persona_activa,),
            )
            for nombre, total, racha, mejor in self.cursor.fetchall():
                line = f"{nombre} — completados: {total or 0} — racha: {racha or 0} — mejor: {mejor or 0}"
                self.lista_habitos.insert(tk.END, line)
        except Exception as e:
            messagebox.showerror("Error BD", f"Error al listar hábitos:\n{e}")
            traceback.print_exc()

    # -----------------------------
    #   REGISTROS
    # -----------------------------
    def registrar_habito_completado(self):
        try:
            sel = self.lista_habitos.curselection()
            if not sel:
                messagebox.showerror("Error", "Seleccione un hábito para marcar como completado.")
                return

            idx = sel[0]
            habito_nombre = self.lista_habitos.get(idx).split(" — ")[0]
            hoy = date.today().isoformat()

            self.cursor.execute(
                """
                SELECT h.id, h.total_completados, h.racha_actual, h.mejor_racha
                FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                WHERE p.nombre = ? AND h.nombre = ?
                """,
                (self.persona_activa, habito_nombre),
            )
            habito_id, total, racha, mejor = self.cursor.fetchone()

            self.cursor.execute("SELECT id FROM registros WHERE habito_id = ? AND fecha = ?", (habito_id, hoy))
            if self.cursor.fetchone():
                messagebox.showinfo("Info", "Este hábito ya fue completado hoy.")
                return

            self.cursor.execute("INSERT INTO registros (habito_id, fecha) VALUES (?, ?)", (habito_id, hoy))

            total = (total or 0) + 1
            ayer = (date.today() - timedelta(days=1)).isoformat()
            self.cursor.execute("SELECT fecha FROM registros WHERE habito_id = ? ORDER BY fecha DESC LIMIT 2", (habito_id,))
            ultimos = [r[0] for r in self.cursor.fetchall()]
            if len(ultimos) >= 2 and ultimos[1] == ayer:
                racha = (racha or 0) + 1
            else:
                racha = 1
            mejor = max(mejor or 0, racha)

            self.cursor.execute(
                "UPDATE habitos SET total_completados=?, racha_actual=?, mejor_racha=? WHERE id=?",
                (total, racha, mejor, habito_id),
            )
            self.conn.commit()
            self.actualizar_lista_habitos()
            self.actualizar_progreso()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo registrar el hábito:\n{e}")
            traceback.print_exc()

    # -----------------------------
    #   NUEVAS FUNCIONES EXTRA
    # -----------------------------
    def imprimir_habitos(self):
        try:
            if not self.persona_activa:
                messagebox.showerror("Error", "Seleccione una persona primero.")
                return

            self.cursor.execute(
                """
                SELECT h.nombre, h.total_completados, h.racha_actual, h.mejor_racha
                FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                WHERE p.nombre = ?
                ORDER BY h.id
                """,
                (self.persona_activa,),
            )
            habitos = self.cursor.fetchall()

            if not habitos:
                messagebox.showinfo("Sin datos", "Esta persona no tiene hábitos registrados.")
                return

            texto = f"HÁBITOS DE {self.persona_activa.upper()}\n\n"
            for nombre, total, racha, mejor in habitos:
                texto += f"🟢 {nombre}\n   - Completados: {total}\n   - Racha actual: {racha}\n   - Mejor racha: {mejor}\n\n"

            top = tk.Toplevel(self.root)
            top.title(f"Reporte de hábitos de {self.persona_activa}")
            text_widget = tk.Text(top, wrap="word", width=60, height=20)
            text_widget.pack(padx=10, pady=10)
            text_widget.insert("1.0", texto)
            text_widget.config(state="disabled")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo imprimir los hábitos:\n{e}")
            traceback.print_exc()

    def consultar_habito(self):
        try:
            if not self.persona_activa:
                messagebox.showerror("Error", "Seleccione una persona primero.")
                return

            nombre_buscar = simpledialog.askstring("Buscar hábito", "Nombre del hábito a consultar:")
            if not nombre_buscar:
                return

            self.cursor.execute(
                """
                SELECT h.nombre, h.total_completados, h.racha_actual, h.mejor_racha, h.fecha_creacion
                FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                WHERE p.nombre = ? AND h.nombre LIKE ?
                """,
                (self.persona_activa, f"%{nombre_buscar}%"),
            )
            resultado = self.cursor.fetchall()

            if not resultado:
                messagebox.showinfo("Sin resultados", f"No se encontró ningún hábito que coincida con '{nombre_buscar}'.")
                return

            texto = f"RESULTADOS ({len(resultado)} encontrado/s)\n\n"
            for nombre, total, racha, mejor, fecha in resultado:
                texto += f"📌 {nombre}\n   - Creado: {fecha}\n   - Completados: {total}\n   - Racha actual: {racha}\n   - Mejor racha: {mejor}\n\n"

            messagebox.showinfo("Consulta de hábitos", texto)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo realizar la consulta:\n{e}")
            traceback.print_exc()

    # -----------------------------
    #   PROGRESO
    # -----------------------------
    def actualizar_progreso(self):
        try:
            if not self.persona_activa:
                self.label_progreso.config(text="Sin persona seleccionada.")
                return

            self.cursor.execute(
                """
                SELECT COUNT(*) FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                WHERE p.nombre = ?
                """,
                (self.persona_activa,),
            )
            total = self.cursor.fetchone()[0]

            hoy = date.today().isoformat()
            self.cursor.execute(
                """
                SELECT COUNT(DISTINCT h.id)
                FROM habitos h
                JOIN personas p ON p.id = h.persona_id
                JOIN registros r ON r.habito_id = h.id
                WHERE p.nombre = ? AND r.fecha = ?
                """,
                (self.persona_activa, hoy),
            )
            completados_hoy = self.cursor.fetchone()[0]

            self.label_progreso.config(text=f"Hábitos: {total} — Completados hoy: {completados_hoy}")
        except Exception as e:
            messagebox.showerror("Error BD", f"Error al actualizar progreso:\n{e}")
            traceback.print_exc()

    # -----------------------------
    #   CERRAR APP
    # -----------------------------
    def on_close(self):
        try:
            if hasattr(self, "conn"):
                self.conn.commit()
                self.conn.close()
        finally:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = HabitosApp(root)
    root.mainloop()
