## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
import matplotlib.pyplot as plt
from logs import log_analisis
from pathlib import Path
import pandas as pd
import config as cf
import html
import re

## -- ## -- ## -- ## --| ANALISIS CONSULTAS |-- ## -- ## -- ## -- ##
def generar_graficas(csv_path, carpetaSalida="/data/graficas"):
    """
    Genera graficas y tablas visuales para comparar benchmarks.
     1. Comparacion global entre modelos.
     2. Tabla global con media, mediana y desviacion.
     3. Una grafica por consulta (agrupando todos sus parametros),
        comparando los modelos en los distintos escenarios.
    Detecta automaticamente los modelos y consultas del CSV.
    """

    # LECTURA Y LIMPIEZA
    datos = pd.read_csv(csv_path, sep=None, engine="python", encoding="utf-8") #Carga datos
    datos.columns = [html.unescape(str(c)).replace("**", "").strip().lower() for c in datos.columns] #Limpia datos
    for columna in ["modelo", "modalidad", "escenario", "consulta"]: #Limpia datos
        datos[columna] = datos[columna].astype("string").str.strip()
    if "parametros" not in datos.columns: datos["parametros"] = ""
    else: datos["parametros"] = datos["parametros"].fillna("").astype(str)
    # Convierte los numeros
    for columna in ["usuarios", "media_ms", "mediana_ms", "desviacion_ms"]:
        datos[columna] = pd.to_numeric(datos[columna], errors="coerce") #Convierte a numeros
    # Excluir resumenes de grupo
    datos = datos[datos["consulta"].str.upper() != "RESUMEN_GRUPO"]
    columnas = ("modelo", "consulta", "media_ms", "mediana_ms")
    datos = datos.dropna(subset=columnas)
    if datos.empty:
        log_analisis.info('[GRAFICAS] --> CSV sin datos')
        raise ValueError("No hay resultados validos para analizar.")
    log_analisis.info('[GRAFICAS] --> CSV leído y limpiado correctamente')

    # CREAR CARPETAS
    carpetaSalida = Path(carpetaSalida)
    carpeta_global = carpetaSalida / "global"
    carpeta_consultas = carpetaSalida / "consultas"
    carpeta_global.mkdir(parents=True, exist_ok=True)
    carpeta_consultas.mkdir(parents=True, exist_ok=True)
    for archivo in carpeta_global.glob("*.png"):
        archivo.unlink()
    for archivo in carpeta_consultas.glob("*.png"):
        archivo.unlink()
    log_analisis.info('[GRAFICAS] --> Carpetas creadas correctamente')

    # COMPARACIONES GLOBALES
    resumen = (datos.groupby("modelo", as_index=False).agg(
            tiempo_medio_ms=("media_ms", "mean"),
            mediana_ms=("mediana_ms", "mean"),
            desviacion_ms=("desviacion_ms", "mean"),
            mediciones=("media_ms", "count")).sort_values("tiempo_medio_ms"))

    # Grafica global
    plt.figure(figsize=(9, 5))
    plt.bar(resumen["modelo"], resumen["tiempo_medio_ms"])
    plt.title("Comparacion global de modelos")
    plt.xlabel("Modelo")
    plt.ylabel("Tiempo medio (ms)")
    plt.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(carpeta_global / "comparacion_global.png", dpi=180)
    plt.close()
    log_analisis.info('[GRAFICAS] --> Global creada correctamente')

    # Tabla global
    fig, ax = plt.subplots(figsize=(10, max(2, len(resumen) * 0.6)))
    ax.axis("off")
    tabla = ax.table(
        cellText=resumen.round(2).values.tolist(),
        colLabels=resumen.columns.tolist(),
        cellLoc="center",
        loc="center")
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(9)
    tabla.scale(1, 1.5)
    plt.title("Resumen global de rendimiento")
    plt.tight_layout()
    plt.savefig(carpeta_global / "resumen_global.png", dpi=180, bbox_inches="tight")
    plt.close()
    log_analisis.info('[GRAFICAS] --> Tabla global creada correctamente')

    # COMPARACIONES POR CONSULTA (Agrupadas globalmente por consulta)
    grupos = datos.groupby("consulta", dropna=False)

    for consulta, grupo in grupos:

        # Calcular media por modelo y escenario para esta consulta (combinando todos sus parámetros)
        comparacion = (
            grupo.groupby(["modalidad", "escenario", "usuarios", "modelo"],
                dropna=False)["media_ms"].mean().reset_index())

        # Etiqueta que identifica cada escenario
        comparacion["escenario_etiqueta"] = comparacion.apply(
            lambda fila: (
                f"{fila['modalidad']} "
                f"{fila['escenario']} "
                f"({fila['usuarios']} usuarios)"), axis=1)

        # Preparar datos para la grafica
        tabla_pivot = comparacion.pivot_table(
            index="escenario_etiqueta",
            columns="modelo",
            values="media_ms",
            aggfunc="mean")
        tabla_pivot = tabla_pivot.sort_index()

        # Grafica de barras agrupadas
        ax = tabla_pivot.plot(kind="bar", figsize=(max(9, len(tabla_pivot) * 1.2), 5.5), width=0.8)
        ax.set_title(f"Consulta: {consulta}")
        ax.set_xlabel("Escenario")
        ax.set_ylabel("Tiempo medio (ms)")
        ax.tick_params(axis="x", rotation=25)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(title="Modelo")
        plt.tight_layout()
        
        # Nombre de archivo seguro basado únicamente en la consulta
        nombre = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(consulta)).lower()
        plt.savefig(carpeta_consultas / f"{nombre}.png", dpi=180, bbox_inches="tight")
        plt.close()
        log_analisis.info(f'[GRAFICAS] --> Gráfica para {consulta} creada correctamente')

    print("\nAnalisis terminado.")
    print(f"Resultados guardados en: {carpetaSalida}")
    print("Modelos detectados:")
    for modelo in sorted(datos["modelo"].unique()):
        print(f" - {modelo}")
    print(f"Consultas analizadas: {datos['consulta'].nunique()}")
    print(f"Mediciones analizadas: {len(datos)}")
    log_analisis.info('[GRAFICAS] --> Completado correctamente')
    return resumen

## -- ## -- ## -- ## --| TEST|-- ## -- ## -- ## -- ##
if __name__ == "__main__":
    generar_graficas(csv_path="resultados.csv", carpetaSalida="/data/graficas")
    