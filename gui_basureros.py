"""
Interfaz gráfica redimensionable para el análisis de sostenibilidad de basureros.
El archivo Excel debe llamarse 'datos_basureros.xlsx' y estar en la misma carpeta.
"""

import os
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from analisis_basureros import main as analisis_main
import pandas as pd

class AppBasureros:
    def __init__(self, root):
        self.root = root
        self.root.title("Análisis de Sostenibilidad - Basureros UCE")
        self.root.geometry("750x650")
        # Permitir redimensionar con límites mínimos
        self.root.minsize(700, 600)
        self.root.resizable(True, True)

        # Variables
        self.radio_cobertura = tk.IntVar(value=40)
        self.paso_grid = tk.DoubleVar(value=0.00025)
        self.poblacion_text = tk.StringVar(value="")
        self.resultados = {}

        # --- Widget principal con grid para mejor control ---
        main_frame = ttk.Frame(root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Título
        titulo = ttk.Label(main_frame, text="Análisis de Sostenibilidad de Basureros",
                           font=("Arial", 16, "bold"))
        titulo.grid(row=0, column=0, columnspan=3, pady=(0, 5))

        subtitulo = ttk.Label(main_frame, text="Universidad Central del Ecuador",
                              font=("Arial", 10))
        subtitulo.grid(row=1, column=0, columnspan=3, pady=(0, 15))

        # Archivo
        ttk.Label(main_frame, text="📂 Archivo: datos_basureros.xlsx (misma carpeta)",
                  font=("Arial", 9)).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))

        # ----- Parámetros en un frame con borde -----
        frame_params = ttk.LabelFrame(main_frame, text="⚙️ Parámetros", padding="10")
        frame_params.grid(row=3, column=0, columnspan=3, sticky=tk.EW, pady=10)

        # Radio
        ttk.Label(frame_params, text="Radio de cobertura (m):").grid(row=0, column=0, sticky=tk.W, padx=5)
        ttk.Spinbox(frame_params, from_=10, to=100, textvariable=self.radio_cobertura, width=8).grid(row=0, column=1, sticky=tk.W, padx=5)

        # Paso
        ttk.Label(frame_params, text="Paso de cuadrícula (grados):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Spinbox(frame_params, from_=0.00005, to=0.001, increment=0.00005, textvariable=self.paso_grid, width=8).grid(row=1, column=1, sticky=tk.W, padx=5)

        # Población
        ttk.Label(frame_params, text="Población (opcional):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        ttk.Entry(frame_params, textvariable=self.poblacion_text, width=30).grid(row=2, column=1, sticky=tk.W, padx=5)
        ttk.Label(frame_params, text="Ej: 'Juris:2500, Cultura:1200'", font=("Arial", 7)).grid(row=2, column=2, sticky=tk.W, padx=5)

        # ----- Botón ejecutar -----
        self.btn_ejecutar = ttk.Button(main_frame, text="▶ Ejecutar análisis", command=self.ejecutar_analisis)
        self.btn_ejecutar.grid(row=4, column=0, columnspan=3, pady=15)

        # ----- Barra de progreso -----
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=5, column=0, columnspan=3, sticky=tk.EW, pady=5)

        # ----- Log (con scrollbar) -----
        log_frame = ttk.Frame(main_frame)
        log_frame.grid(row=6, column=0, columnspan=3, sticky=tk.NSEW, pady=5)
        self.log_text = tk.Text(log_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text['yscrollcommand'] = scrollbar.set
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # ----- Panel de indicadores (se muestra al final) -----
        self.frame_indicadores = ttk.LabelFrame(main_frame, text="📊 Indicadores calculados", padding="10")
        self.frame_indicadores.grid(row=7, column=0, columnspan=3, sticky=tk.EW, pady=10)
        self.lbl_distancia = ttk.Label(self.frame_indicadores, text="Distancia promedio: --", font=("Arial", 10, "bold"))
        self.lbl_distancia.pack(side=tk.LEFT, padx=10)
        self.lbl_area = ttk.Label(self.frame_indicadores, text="Área cubierta: --", font=("Arial", 10, "bold"))
        self.lbl_area.pack(side=tk.LEFT, padx=10)
        self.lbl_usuarios = ttk.Label(self.frame_indicadores, text="Usuarios por basurero: --", font=("Arial", 10, "bold"))
        self.lbl_usuarios.pack(side=tk.LEFT, padx=10)
        self.frame_indicadores.grid_remove()  # ocultar al inicio

        # ----- Botones de resultados -----
        frame_botones = ttk.Frame(main_frame)
        frame_botones.grid(row=8, column=0, columnspan=3, pady=10)
        self.btn_abrir_mapa = ttk.Button(frame_botones, text="🌍 Abrir mapa", command=self.abrir_mapa, state=tk.DISABLED)
        self.btn_abrir_mapa.pack(side=tk.LEFT, padx=5)
        self.btn_abrir_dashboard = ttk.Button(frame_botones, text="📊 Ver dashboard", command=self.abrir_dashboard, state=tk.DISABLED)
        self.btn_abrir_dashboard.pack(side=tk.LEFT, padx=5)
        self.btn_abrir_carpeta = ttk.Button(frame_botones, text="📁 Abrir carpeta", command=self.abrir_carpeta, state=tk.DISABLED)
        self.btn_abrir_carpeta.pack(side=tk.LEFT, padx=5)

        # Hacer que la fila del log se expanda verticalmente
        main_frame.rowconfigure(6, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.columnconfigure(2, weight=1)

    # ---------- Métodos auxiliares ----------
    def log(self, mensaje):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, mensaje + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def actualizar_indicadores(self, dist, area, usuarios_prom):
        self.lbl_distancia.config(text=f"Distancia promedio: {dist:.1f} m")
        self.lbl_area.config(text=f"Área cubierta: {area:.1f} %")
        if usuarios_prom is not None:
            self.lbl_usuarios.config(text=f"Usuarios por basurero: {usuarios_prom:.1f}")
        else:
            self.lbl_usuarios.config(text="Usuarios por basurero: No disponible")
        self.frame_indicadores.grid()  # mostrar

    def ejecutar_analisis(self):
        if not os.path.exists("datos_basureros.xlsx"):
            messagebox.showerror("Error", "No se encuentra 'datos_basureros.xlsx' en la carpeta actual.")
            return

        radio = self.radio_cobertura.get()
        paso = self.paso_grid.get()
        poblacion_str = self.poblacion_text.get().strip()

        poblacion_dict = {}
        if poblacion_str:
            try:
                for item in poblacion_str.split(','):
                    if ':' in item:
                        facultad, num = item.split(':')
                        poblacion_dict[facultad.strip()] = int(num.strip())
            except Exception:
                messagebox.showerror("Error", "Formato incorrecto. Usa 'Facultad:cantidad, ...'")
                return

        self.btn_ejecutar.config(state=tk.DISABLED)
        self.progress.start(10)
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete('1.0', tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.btn_abrir_mapa.config(state=tk.DISABLED)
        self.btn_abrir_dashboard.config(state=tk.DISABLED)
        self.btn_abrir_carpeta.config(state=tk.DISABLED)
        self.frame_indicadores.grid_remove()
        self.resultados = {}

        def callback_progreso(mensaje):
            self.root.after(0, lambda: self.log(mensaje))

        def tarea_larga():
            try:
                resultado = analisis_main(
                    archivo_excel="datos_basureros.xlsx",
                    radio_cobertura_m=radio,
                    paso_grid=paso,
                    poblacion_por_facultad=poblacion_dict,
                    callback=callback_progreso
                )
                self.root.after(0, lambda: self.finalizar_analisis(resultado))
            except Exception as e:
                self.root.after(0, lambda: self.mostrar_error(str(e)))

        threading.Thread(target=tarea_larga, daemon=True).start()

    def finalizar_analisis(self, resultado):
        self.progress.stop()
        self.btn_ejecutar.config(state=tk.NORMAL)
        self.resultados = resultado

        dist = resultado.get('distancia_promedio', 0)
        area = resultado.get('porcentaje_area_cubierta', 0)
        usuarios_prom = None
        ruta_usuarios = resultado.get('usuarios', '')
        if os.path.exists(ruta_usuarios):
            try:
                df_usuarios = pd.read_csv(ruta_usuarios)
                if 'usuarios_por_basurero' in df_usuarios.columns:
                    validos = df_usuarios['usuarios_por_basurero'].dropna()
                    if not validos.empty:
                        usuarios_prom = validos.mean()
            except:
                pass

        self.actualizar_indicadores(dist, area, usuarios_prom)

        self.log("✅ Análisis completado con éxito.")
        self.log(f"📊 Dashboard: {resultado.get('dashboard', '')}")
        self.log(f"🗺️ Mapa GIS: {resultado.get('mapa', '')}")
        self.log(f"📈 Distancia promedio: {dist:.1f} m")
        self.log(f"📈 Área cubierta: {area:.1f}%")

        if resultado.get('mapa'):
            self.btn_abrir_mapa.config(state=tk.NORMAL)
        if resultado.get('dashboard'):
            self.btn_abrir_dashboard.config(state=tk.NORMAL)
        if any(resultado.values()):
            self.btn_abrir_carpeta.config(state=tk.NORMAL)

        # Opcional: abrir dashboard automáticamente (descomentar si se desea)
        # self.root.after(1500, self.abrir_dashboard)

    def mostrar_error(self, error):
        self.progress.stop()
        self.btn_ejecutar.config(state=tk.NORMAL)
        self.log(f"❌ Error: {error}")
        messagebox.showerror("Error en el análisis", f"Ocurrió un error:\n{error}")

    def abrir_mapa(self):
        ruta = self.resultados.get('mapa')
        if ruta and os.path.exists(ruta):
            import webbrowser
            webbrowser.open(ruta)
        else:
            messagebox.showwarning("Aviso", "El mapa no está disponible.")

    def abrir_dashboard(self):
        ruta = self.resultados.get('dashboard')
        if ruta and os.path.exists(ruta):
            import subprocess
            try:
                if os.name == 'nt':
                    os.startfile(ruta)
                else:
                    subprocess.run(['xdg-open', ruta])
            except Exception:
                messagebox.showwarning("Aviso", "No se pudo abrir el dashboard.")
        else:
            messagebox.showwarning("Aviso", "El dashboard no está disponible.")

    def abrir_carpeta(self):
        carpeta = os.path.dirname(self.resultados.get('mapa', ''))
        if carpeta and os.path.exists(carpeta):
            import subprocess
            try:
                if os.name == 'nt':
                    os.startfile(carpeta)
                else:
                    subprocess.run(['xdg-open', carpeta])
            except Exception:
                messagebox.showwarning("Aviso", "No se pudo abrir la carpeta.")
        else:
            messagebox.showwarning("Aviso", "La carpeta de resultados no existe.")


if __name__ == "__main__":
    root = tk.Tk()
    app = AppBasureros(root)
    root.mainloop()