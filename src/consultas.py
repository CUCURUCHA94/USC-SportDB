## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
import os
import json
import time


## -- ## -- ## -- ## --| CONFIGURAR |-- ## -- ## -- ## -- ##
ARCHIVOS_SQL = ['relacional.sql']
REPETICIONES = 30

#----| Obtener ruta del archivo
def obtener_ruta(nombre_archivo):
    #obtener_directorio_actual_y_subir_a_raiz
    ruta_src = os.path.dirname(os.path.abspath(__file__))
    ruta_raiz = os.path.dirname(ruta_src)
    return os.path.join(ruta_raiz, 'consultas', nombre_archivo)

#----| Cargar en memoria las consultas SQL
def cargar_sql(ruta_sql):
    with open(ruta_sql, 'r', encoding='utf-8') as archivo:
        contenido = archivo.read()
    consultas = {}
    nombre_actual = None
    lineas_sql = []
    #----| Buscar el nombre de la consulta
    for linea in contenido.splitlines():
        if linea.strip().startswith('-- nombre:'):
            if nombre_actual:
                consultas[nombre_actual] = '\n'.join(lineas_sql).strip()
            nombre_actual = linea.split(':', 1)[1].strip()
            lineas_sql = []
        elif nombre_actual:
            lineas_sql.append(linea)
    if nombre_actual:
        consultas[nombre_actual] = '\n'.join(lineas_sql).strip()
    return consultas

#----| Cargar los parámetros
def cargar_parametros():
    ruta_json = obtener_ruta('param.json')
    if not os.path.isfile(ruta_json):
        return {}
    with open(ruta_json, 'r', encoding='utf-8') as archivo:
        return json.load(archivo)

#----| Medir Ejecucion
async def medir_ejecucion(conn, sql, parametros=()):
    """Lanza la consulta y mide el tiempo que tarda en realizar la consulta"""
    inicio = time.perf_counter()
    filas = await conn.fetch(sql, *parametros)
    duracion_ms = (time.perf_counter() - inicio) * 1000
    return duracion_ms, filas