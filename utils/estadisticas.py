import os
import matplotlib.pyplot as plt
from datetime import datetime

def calcular_estadisticas(historial):
    """
    Calcula el promedio por ciclo y genera los datos de evolución temporal.
    """
    estadisticas = {}
    progreso = []  # (fecha, puntaje)

    for registro in historial:
        ciclo = registro.get("ciclo", "Desconocido")
        puntaje = registro.get("puntaje", 0)
        fecha = registro.get("fecha", datetime.utcnow())

        # Guardar datos para línea temporal
        progreso.append((fecha, puntaje))

        # Calcular promedio por ciclo
        if ciclo not in estadisticas:
            estadisticas[ciclo] = {"total": 0, "count": 0}
        estadisticas[ciclo]["total"] += puntaje
        estadisticas[ciclo]["count"] += 1

    # Promedios
    for ciclo, datos in estadisticas.items():
        datos["promedio"] = round(datos["total"] / datos["count"], 2)

    # Ordenar progreso por fecha
    progreso.sort(key=lambda x: x[0])

    return estadisticas, progreso


def generar_grafico_estadisticas(nombre, data_usuario, progreso):
    """
    Genera un gráfico combinado (barras y línea temporal) con los puntajes del usuario.
    Retorna la ruta del PNG generado.
    """
    if not data_usuario and not progreso:
        return None

    # === CONFIGURAR FIGURA ===
    fig, ax1 = plt.subplots(figsize=(10, 6))
    fig.suptitle(f"Desempeño Académico de {nombre}", fontsize=15, fontweight="bold")

    # --- GRÁFICO DE BARRAS: Promedio por ciclo ---
    if data_usuario:
        ciclos = list(data_usuario.keys())
        promedios = [data_usuario[c]["promedio"] for c in ciclos]
        ax1.bar(ciclos, promedios, color="skyblue", alpha=0.7, label="Promedio por Ciclo")
        ax1.set_xlabel("Ciclo")
        ax1.set_ylabel("Promedio de Puntaje (%)")
        ax1.set_ylim(0, 100)
        ax1.grid(axis="y", linestyle="--", alpha=0.5)

    # --- GRÁFICO DE LÍNEA: Progreso temporal ---
    if progreso:
        fechas = [p[0].strftime("%d/%m") for p in progreso]
        puntajes = [p[1] for p in progreso]
        ax2 = ax1.twinx()
        ax2.plot(fechas, puntajes, color="orange", marker="o", label="Progreso Temporal")
        ax2.set_ylabel("Puntaje (%)")
        ax2.set_ylim(0, 100)

    # --- LEYENDA COMBINADA ---
    handles, labels = [], []
    for ax in [ax1, ax2] if "ax2" in locals() else [ax1]:
        h, l = ax.get_legend_handles_labels()
        handles += h
        labels += l
    plt.legend(handles, labels, loc="upper left")

    # --- GUARDAR IMAGEN ---
    nombre_archivo = f"estadisticas_{nombre}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(nombre_archivo)
    plt.close()

    return nombre_archivo
