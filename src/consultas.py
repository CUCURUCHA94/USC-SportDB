## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import log_consultas
import config as cf
import statistics
import asyncio
import random
import time
import json
import csv
import os

## -- ## -- ## -- ## --| IMPORTAR NEO4J|-- ## -- ## -- ## -- ##
from neo4j import AsyncGraphDatabase
import re

## -- ## -- ## -- ## --| CONFIGURAR |-- ## -- ## -- ## -- ##
ARCHIVOS_SQL = cf.ARCHIVOS_SQL
REPETICIONES = cf.REPETICIONES
USUARIOS_SIMULTANEOS = cf.USUARIOS_SIMULTANEOS
REPETICIONES_CONCURRENTES = cf.REPETICIONES_CONCURRENTES

## -- ## -- ## -- ## --| Funciones Auxiliares |-- ## -- ## -- ## -- ##
#----| Obtener ruta del archivo
def crear_ruta(nombre_archivo: str) -> str:
    """
    Crea la ruta al archivo de consultas. A partir de un nombre
    obtiene la ruta completa para utilizar en el resto de funciones.
    (Solo devuelve bien si esta dentro de la carpeta: consultas)
    """
    try:
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        log_consultas.info('[RUTA] --> Creada con éxito')
        return os.path.join(ruta_raiz, 'consultas', nombre_archivo)
    except Exception as e:
        log_consultas.error(f'[RUTA] --> No se pudo crear: {e}')
        return ''


#----| Cargar en memoria las consultas SQL
def cargar_sql(ruta_sql: str) -> dict:
    """
    Abre el archivo de las consultas especificado y guarda en un diccionario
    el nombre de la consulta y su consulta en sql. Devuelve dicho diccionario.
    """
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
    log_consultas.info('[IMPORT] --> Consultas cargadas con éxito')
    return consultas

#----| Cargar los parámetros
def cargar_parametros(parametros: str) -> dict:
    """
    Carga los parametros en memoria a partir del nombre del archivo de
    parametros para poder utilizarlos en funciones posteriores. Permite
    utilizar distintos archivos para pruebas y demás.
    """
    ruta_json = crear_ruta(parametros)
    if not os.path.isfile(ruta_json):
        log_consultas.warning(f'[PARAMETROS] --> No se encontro {parametros}')
        return {}
    with open(ruta_json, 'r', encoding='utf-8') as archivo:
        log_consultas.info(f'[PARAMETROS] --> Cargados correctamente')
        return json.load(archivo)


#----| Medir Ejecucion
async def medir_ejecucion(conn, sql, parametros=()) -> tuple[float, int]:
    """
    Lanza la consulta y mide el tiempo que tarda en realizarla
    La reutilizaremos con ejecutar usuario y sera la llamada
    por defecto en las llamadas secuenciales

    Returns:
        tuple[float, list]:
            - duracion_ms (float): El tiempo que tardó la base de datos en ms.
            - filas (int): Numero de filas devueltas
    """
    inicio = time.perf_counter()
    filas = await conn.fetch(sql, *parametros)
    duracion_ms = (time.perf_counter() - inicio) * 1000
    return duracion_ms, len(filas)

#----| Ejecutar una consulta simulando a un usuario
async def ejecutar_usuario(pool, sql, parametros) -> tuple[float, float, int]:
    """
    Ejecuta una consulta con una conexión propia, es el tiempo total que 
    espera el usuario, incluyendo la espera para conseguir una conexión del pool.
    Se usara solo para simular la ejecucion concurrente.
    Returns:
        tuple[float, float, int]: Una tupla que contiene:
            - tiempo_total (float): El tiempo total (espera  + ejecución) en ms
            - tiempo_sql (float): El tiempo solo de consulta en ms
            - len(filas) (int): El número total de filas devueltas.
    """
    inicio = time.perf_counter()
    async with pool.acquire() as conn:
        tiempo_sql, n_filas = await medir_ejecucion(conn, sql, parametros)
    tiempo_total = (time.perf_counter() - inicio) * 1000
    return tiempo_total, tiempo_sql, n_filas

#----| Ejecutar consultas simultáneamente
async def ejecutar_concurrentes(pool, trabajos) -> tuple[list, float]:
    """
    Lanza varias consultas simultáneamente y mide el tiempo total
    necesario para completar todas las ejecuciones.

    Returns:
        tuple[list, float]: Una tupla que contiene:
            - respuestas (list): Lista con los resultados de cada 'ejecutar_usuario'.
            - tiempo_grupo (float): El tiempo total que tardó el grupo entero en finalizar en ms.
    """
    tareas = [ejecutar_usuario(pool, sql, parametros)
        for sql, parametros in trabajos]
    inicio = time.perf_counter()
    respuestas = await asyncio.gather(*tareas, return_exceptions=True)
    tiempo_grupo = (time.perf_counter() - inicio) * 1000
    return respuestas, tiempo_grupo

#----| Calcular estadísticas de una lista de tiempos
def calcular_estadisticas(tiempos: list) -> dict:
    """
    Calcula media, mediana y desviación estándar.
    """
    return {'media': statistics.mean(tiempos),
            'mediana': statistics.median(tiempos),
            'desviacion': (statistics.stdev(tiempos)
                        if len(tiempos) > 1 else 0.0)}

#----| Guardar resultados en una estructura común
def guardar_resultado(resultados, modelo, modalidad, escenario, usuarios,
    consulta, repeticiones, tiempos, filas, parametros, tiempo_grupo=None):
    """
    Guarda y formatea los datos para que sea mas facil de guardar luego en un csv
    """
    if tiempos:
        estadisticas = calcular_estadisticas(tiempos)
        media = round(estadisticas['media'], 3)
        mediana = round(estadisticas['mediana'], 3)
        desviacion = round(estadisticas['desviacion'], 3)
    else:
        media = None
        mediana = None
        desviacion = None
    resultados.append({'modelo': modelo, 'modalidad': modalidad, 'escenario': escenario,
        'usuarios': usuarios, 'consulta': consulta, 'media_ms': media, 'mediana_ms': mediana,
        'desviacion_ms': desviacion, 'repeticiones': repeticiones, 'filas': filas,
        'tiempo_grupo_ms': tiempo_grupo, #Dump de abajo transforma json a texto
        'parametros': (json.dumps(parametros, ensure_ascii=False) if parametros is not None else None),})


## -- ## -- ## -- ## --| CONSULTAS SQL |-- ## -- ## -- ## -- ##
#----| Probar consultas
async def consultas_sql(pool,
                        archivos=ARCHIVOS_SQL,
                        repeticiones=REPETICIONES,
                        usuarios_sim=USUARIOS_SIMULTANEOS,
                        repeticion_conc=REPETICIONES_CONCURRENTES,
                        param: str = 'param.json',
                        seed: int = 204406):
    """
    Ejecuta las consultas de cada modelo SQL en secuencial
    aleatoria y concurrente, y exporta los resultados a un CSV.
    Utilizamos seed para que se reproduzca bien

    Args:
        - pool: el pool de conexion
        - archivos: lo sacamos de config, es el nombre de los archivos
        - param (str): el nombre del archivo de los parametros
        - seed (int): semilla para repetir el random
    """
    random.seed(seed)
    parametros_config = cargar_parametros(param)
    resultados = []

    #----| Para cada archivo de consultas
    for archivo_sql in archivos:
        ruta_sql = crear_ruta(archivo_sql)
        if not os.path.isfile(ruta_sql):
            log_consultas.warning(f'[INIT] --> No se encontró {archivo_sql}')
            continue  #Igual alguno no existe

        #----| Cargamos las consultas y nombre + variables
        consultas = cargar_sql(ruta_sql)
        modelo = os.path.splitext(archivo_sql)[0]
        if not consultas:
            log_consultas.warning(
                f'[INIT] --> No hay consultas en {archivo_sql}')
            continue
        medias_todas_consultas = []
        consultas_correctas = 0
        consultas_fallidas = 0
        param_grid = []
        log_consultas.info(f'[INIT] --> Ejecutando {archivo_sql}')
        #TODO: eliminar prints
        print(f'\n{"=" * 60}')
        print(f'MODELO: {modelo}')
        print(f'{"=" * 60}')

        #----| Preparamos todas las combinaciones de consulta y parámetros
        for nombre, sql in consultas.items():
            casos = parametros_config.get(nombre, [[]])  #Cada consutla
            for parametros in casos:  #Hacemos la combinaicion con sus parametros, luego añado a opciones
                param_grid.append({
                    'nombre': nombre,
                    'sql': sql,
                    'parametros': parametros
                })
        if not param_grid:
            log_consultas.warning(
                f'[INIT] --> No hay combinaciones para {modelo}')
            continue
        log_consultas.info('[INIT] --> Combinaciones creadas correctamente')

        ## -- ## -- | 1. EJECUCIÓN SECUENCIAL ALEATORIA | -- ## -- ##
        log_consultas.info('[SECUENCIAL] --> Inicio de ejecuciones aleatorias')
        print(
            '\n--- EJECUCIÓN SECUENCIAL ALEATORIA ---')  #TODO: eliminar print

        #----| Creamos una lista con todas las repeticiones
        trabajos = []
        for opcion in param_grid:
            for _ in range(repeticiones):
                trabajos.append(opcion)
        random.shuffle(trabajos)  #Las mezclamos para aleatorio
        mediciones = {}  #Guardamos para medir
        async with pool.acquire() as conn:  #Solo UNA conexion para todo
            #----| Recorremos la lista ya mezclada de trabajos
            for trabajo in trabajos:
                nombre = trabajo['nombre']
                sql = trabajo['sql']
                parametros = trabajo['parametros']
                clave_combinacion = (nombre,
                                     json.dumps(parametros,
                                                ensure_ascii=False))
                if clave_combinacion not in mediciones:  #Si no es repetida
                    mediciones[clave_combinacion] = {
                        'nombre': nombre,
                        'parametros': parametros,
                        'tiempos': [],
                        'filas': 0
                    }
                try:  #En secuencial medimos la ejecucion
                    tiempo_ms, n_filas = await medir_ejecucion(
                        conn, sql, parametros)
                    mediciones[clave_combinacion]['tiempos'].append(tiempo_ms)
                    mediciones[clave_combinacion]['filas'] = n_filas
                except Exception as error:
                    log_consultas.error(
                        f'[SECUENCIAL] --> Error en {clave_combinacion}: {error}'
                    )

        #----| Calculamos las estadísticas de cada combinación
        mediaXconsulta = {}
        #[dato1: {nombre:x, parametros:}, dato2: {nombre:x, parametros:}]
        for datos in mediciones.values():
            nombre = datos['nombre']
            parametros = datos['parametros']
            tiempos = datos['tiempos']
            if tiempos:
                estadisticas = calcular_estadisticas(tiempos)
                media = estadisticas['media']
                mediana = estadisticas['mediana']
                desviacion = estadisticas['desviacion']

                #----| Guardamos la media de la combinacion
                mediaXconsulta.setdefault(nombre, []).append(media)
                consultas_correctas += 1
                guardar_resultado(resultados, modelo,
                                  'secuencial', 'aleatorio', 1, nombre,
                                  len(tiempos), tiempos, datos['filas'],
                                  parametros)

                print(  #TODO: eliminar prints
                    f'[SECUENCIAL] {nombre}, parámetros={parametros}: '
                    f'media={media:.3f} ms, '
                    f'mediana={mediana:.3f} ms, '
                    f'desv=±{desviacion:.3f} ms, '
                    f'filas={datos["filas"]}, '
                    f'ejecuciones={len(tiempos)}/{repeticiones}')
                log_consultas.debug(f'[SECUENCIAL] --> LLEGO AL PRINT ')
            else:
                consultas_fallidas += 1

        log_consultas.debug(f'[SECUENCIAL] --> TRAS BUCLE DE MEDICIONES')

        #----| Calculamos la media de cada consulta
        for nombre, medias in mediaXconsulta.items():
            log_consultas.debug(
                f'[SECUENCIAL] --> ITERACION DE MEDIA X CONSULTA')
            media_consulta = statistics.mean(medias)
            medias_todas_consultas.append(media_consulta)
            print(f'Media secuencial de {nombre}: {media_consulta:.3f} ms'
                  )  #TODO: eliminar prints

        log_consultas.info(
            f'[SECUENCIAL] --> Simulacion ejecutada correctamente')

        ## -- ## -- | 2. EJECUCIÓN CONCURRENTE | -- ## -- ##
        escenarios = ['misma_consulta', 'consultas_diferentes', 'aleatorio']
        for indice_escenario, escenario in enumerate(escenarios):
            log_consultas.info(f'[CONCURRENTE] --> Inicio de {escenario}')
            mediciones_concurrentes = {}
            tiempos_grupo = []
            rng = random.Random(seed + indice_escenario)
            print(
                f'\n--- CONCURRENTE: {escenario} ---')  #TODO: eliminar prints

            #----| Repetimos las veces el experimento y seleccionamos consulta x user
            for repeticion in range(repeticion_conc):
                #Todos ejecutan la misma consulta y los mismos parámetros
                if escenario == 'misma_consulta':
                    nombres_disponibles = list(consultas.keys())
                    nombre = nombres_disponibles[repeticion %
                                                 len(nombres_disponibles)]
                    opciones = [
                        opcion for opcion in param_grid
                        if opcion['nombre'] == nombre
                    ]
                    opcion = rng.choice(opciones)
                    seleccionadas = [opcion for _ in range(usuarios_sim)]
                #Cada usuario ejecuta una consulta SQL diferente
                elif escenario == 'consultas_diferentes':
                    nombres_disponibles = list(consultas.keys())
                    cantidad = min(usuarios_sim, len(nombres_disponibles))
                    nombres_seleccionados = rng.sample(nombres_disponibles,
                                                       cantidad)
                    seleccionadas = [
                        rng.choice([
                            opcion for opcion in param_grid
                            if opcion['nombre'] == nombre
                        ]) for nombre in nombres_seleccionados
                    ]
                #Cada usuario recibe una combinación aleatoria
                else:
                    seleccionadas = [
                        rng.choice(param_grid) for _ in range(usuarios_sim)
                    ]

                #----| Trabajos de tanda
                trabajos_concurrentes = [(opcion['sql'], opcion['parametros'])
                                         for opcion in seleccionadas]
                respuestas, tiempo_total = await ejecutar_concurrentes(
                    pool, trabajos_concurrentes)
                tiempos_grupo.append(tiempo_total)

                #----| Procesamos el resultado de cada usuario
                for opcion, respuesta in zip(seleccionadas, respuestas):
                    nombre = opcion['nombre']
                    parametros = opcion['parametros']
                    clave_combinacion = (nombre,
                                         json.dumps(parametros,
                                                    ensure_ascii=False))

                    if clave_combinacion not in mediciones_concurrentes:
                        mediciones_concurrentes[clave_combinacion] = {
                            'nombre': nombre,
                            'parametros': parametros,
                            'tiempos': [],
                            'filas': 0
                        }
                    if isinstance(respuesta, Exception):
                        log_consultas.error(
                            f'[{escenario}] --> Error en {nombre} con parámetros={parametros}: {respuesta}'
                        )
                    else:
                        #----| Guardamos el tiempo experimentado por el usuario
                        tiempo_total_usuario, _, n_filas = respuesta
                        mediciones_concurrentes[clave_combinacion][
                            'tiempos'].append(tiempo_total_usuario)
                        mediciones_concurrentes[clave_combinacion][
                            'filas'] = n_filas

            #----| Calculamos las estadísticas de cada combinación
            for datos in mediciones_concurrentes.values():
                nombre = datos['nombre']
                parametros = datos['parametros']
                tiempos = datos['tiempos']
                if tiempos:
                    estadisticas = calcular_estadisticas(tiempos)
                    media = estadisticas['media']
                    mediana = estadisticas['mediana']
                    desviacion = estadisticas['desviacion']
                    guardar_resultado(resultados, modelo, 'concurrente',
                                      escenario, USUARIOS_SIMULTANEOS, nombre,
                                      len(tiempos), tiempos, datos['filas'],
                                      parametros)
                    print(  #TODO: eliminar prints
                        f'[{escenario}] {nombre}, parámetros={parametros}: '
                        f'media={media:.3f} ms, '
                        f'mediana={mediana:.3f} ms, '
                        f'desv=±{desviacion:.3f} ms, '
                        f'filas={datos["filas"]}, '
                        f'ejecuciones={len(tiempos)}')

            #----| Calculamos las estadísticas del tiempo total de cada tanda
            if tiempos_grupo:
                estadisticas_grupo = calcular_estadisticas(tiempos_grupo)
                media_grupo = estadisticas_grupo['media']
                mediana_grupo = estadisticas_grupo['mediana']
                desviacion_grupo = estadisticas_grupo['desviacion']

                print(  #TODO: eliminar prints
                    f'Tiempo total del grupo ({escenario}): '
                    f'media={media_grupo:.3f} ms, '
                    f'mediana={mediana_grupo:.3f} ms, '
                    f'desv=±{desviacion_grupo:.3f} ms')

                #----| Guardamos el resumen de las tandas concurrentes
                guardar_resultado(resultados, modelo, 'concurrente', escenario,
                                  USUARIOS_SIMULTANEOS, 'RESUMEN_GRUPO',
                                  len(tiempos_grupo), tiempos_grupo, 0, None,
                                  round(media_grupo, 3))

    ## -- ## -- | 3. EXPORTAMOS | -- ## -- ##
    ruta_csv = crear_ruta('resultados_sql.csv')
    columnas = [
        'modelo', 'modalidad', 'escenario', 'usuarios', 'consulta',
        'parametros', 'media_ms', 'mediana_ms', 'desviacion_ms',
        'repeticiones', 'filas', 'tiempo_grupo_ms'
    ]
    #----| Todo al csv
    try:
        with open(ruta_csv, 'w', newline='', encoding='utf-8') as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=columnas)
            escritor.writeheader()
            escritor.writerows(resultados)
        log_consultas.info('[EXPORTACION] --> SQL completado y exportado')
    except Exception as e:
        log_consultas.info(f'[EXPORTACION] --> Exportacion fallida: {e}')


## -- ## -- ## -- ## --| CONSULTAS MONGO |-- ## -- ## -- ## -- ##




## -- ## -- ## -- ## --| CONSULTAS NEO4J |-- ## -- ## -- ## -- ##
def cargar_cypher(ruta):
    """
    Carga las consultas Cypher desde un archivo.
    Cada consulta debe comenzar por // -- nombre:
    """
    with open(ruta, 'r', encoding='utf-8') as archivo: contenido = archivo.read()

    partes = re.split( r'(?m)^\s*//\s*(?:--\s*)?nombre:\s*([^\n]+)$', contenido )
    consultas = {}

    for i in range(1, len(partes) - 1, 2):
        nombre = partes[i].strip()
        cypher = partes[i + 1].strip().rstrip(';').strip()
        if cypher:
            consultas[nombre] = cypher

    return consultas

async def medir_ejecucion_neo4j(driver, cypher):
    """
    Ejecuta una consulta Cypher y mide su duración.
    """
    inicio = time.perf_counter()

    async with driver.session(database="neo4j") as session:
        resultado = await session.run(cypher)
        filas = 0
        async for registro in resultado:
            filas += 1
        await resultado.consume()
    duracion_ms = (time.perf_counter() - inicio) * 1000
    return duracion_ms, filas

def exportar_resultados_neo4j(resultados):
    """
    Engade os resultados de Neo4J ao CSV existente,
    conservando os resultados SQL.
    """
    ruta_csv = crear_ruta('resultados_sql.csv')
    columnas = [ 'modelo', 'modalidad', 'escenario', 'usuarios', 'consulta', 'parametros', 'media_ms', 'mediana_ms', 'desviacion_ms', 'repeticiones', 'filas', 'tiempo_grupo_ms' ]
    anteriores = []
    if os.path.exists(ruta_csv):
        with open(ruta_csv, 'r', newline='', encoding='utf-8') as archivo:
            lector = csv.DictReader(archivo)
            anteriores = [fila for fila in lector if fila['modelo'] != 'neo4j' ]
    with open(ruta_csv, 'w', newline='', encoding='utf-8') as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(anteriores + resultados)

    log_consultas.info(
        '[NEO4J] --> Resultados exportados correctamente'
    )



async def consultas_neo4j(archivo=cf.NEO4J_CONSULTAS, repeticiones=REPETICIONES, usuarios_sim=USUARIOS_SIMULTANEOS, repeticion_conc=REPETICIONES_CONCURRENTES, seed=204406 ):
    """
    Ejecuta las consultas Cypher en Neo4J.
    Realiza pruebas secuenciales y concurrentes, calcula estadísticas y exporta los resultados al CSV compartido con PostgreSQL.
    """
    #----| CONFIGURACIÓN
    ruta_cypher = crear_ruta(archivo)

    if not os.path.isfile(ruta_cypher):
        log_consultas.error( f'[NEO4J] --> No se encontró {archivo}' )
        return []

    consultas = cargar_cypher(ruta_cypher)

    if not consultas:
        log_consultas.warning( '[NEO4J] --> No hay consultas disponibles')
        return []

    modelo = 'neo4j'
    resultados = []

    rng = random.Random(seed)

    driver = AsyncGraphDatabase.driver( cf.NEO4J_URI, auth=(cf.NEO4J_USER, cf.NEO4J_PASSWORD) )

    #----| FUNCIÓN INTERNA PARA EXECUTAR UNHA CONSULTA
    async def ejecutar_cypher(cypher):
        inicio = time.perf_counter()

        async with driver.session(database=cf.NEO4J_DATABASE) as session:
            resultado = await session.run(cypher)
            filas = 0
            async for registro in resultado:
                filas += 1
            await resultado.consume()

        duracion_ms = ( time.perf_counter() - inicio ) * 1000
        return duracion_ms, filas

    try:
        await driver.verify_connectivity()
        log_consultas.info( '[NEO4J] --> Conexión establecida correctamente')

        print(f'\n{"=" * 60}')
        print('MODELO: NEO4J')
        print(f'{"=" * 60}')

        ## -- ## -- | 1. EJECUCIÓN SECUENCIAL ALEATORIA | -- ## -- ##

        log_consultas.info( '[NEO4J] --> Inicio de ejecución secuencial' )

        print('\n--- EJECUCIÓN SECUENCIAL ALEATORIA ---')
        trabajos = []

        for nombre, cypher in consultas.items():
            for _ in range(repeticiones):
                trabajos.append((nombre, cypher))

        rng.shuffle(trabajos)
        mediciones = {}

        for nombre, cypher in trabajos:

            if nombre not in mediciones:
                mediciones[nombre] = { 'tiempos': [], 'filas': 0 }

            try:
                tiempo_ms, n_filas = await ejecutar_cypher( cypher )
                mediciones[nombre]['tiempos'].append( tiempo_ms)
                mediciones[nombre]['filas'] = n_filas

            except Exception as error:
                log_consultas.error( f'[NEO4J SECUENCIAL] --> ' f'Error en {nombre}: {error}' )

        #----| CALCULAR ESTADÍSTICAS

        for nombre, datos in mediciones.items():
            tiempos = datos['tiempos']
            if not tiempos:
                continue

            estadisticas = calcular_estadisticas(tiempos)

            guardar_resultado( resultados, modelo, 'secuencial', 'aleatorio', 1, nombre, len(tiempos), tiempos, datos['filas'], {} )

            print(
                f'[NEO4J SECUENCIAL] {nombre}: '
                f'media={estadisticas["media"]:.3f} ms, '
                f'mediana={estadisticas["mediana"]:.3f} ms, '
                f'desv=±{estadisticas["desviacion"]:.3f} ms, '
                f'filas={datos["filas"]}'
            )

        ## -- ## -- | 2. EJECUCIÓN CONCURRENTE| -- ## -- ##
        escenarios = [ 'misma_consulta', 'consultas_diferentes', 'aleatorio' ]
        nombres = list(consultas.keys())

        for indice_escenario, escenario in enumerate( escenarios ):
            log_consultas.info( f'[NEO4J CONCURRENTE] --> {escenario}' )
            print(f'\n--- CONCURRENTE: {escenario} ---')
            rng_escenario = random.Random( seed + indice_escenario )

            mediciones_concurrentes = {}
            tiempos_grupo = []

            for repeticion in range(repeticion_conc):
                #----| SELECCIONAR CONSULTAS
                if escenario == 'misma_consulta':
                    nombre = nombres[repeticion % len(nombres)]
                    seleccionadas = [nombre for _ in range(usuarios_sim)]

                elif escenario == 'consultas_diferentes':
                    cantidad = min(usuarios_sim, len(nombres))
                    seleccionadas = rng_escenario.sample(nombres,cantidad)

                else:
                    seleccionadas = [rng_escenario.choice(nombres) for _ in range(usuarios_sim)]

                #----| EXECUTAR EN PARALELO
                inicio_grupo = time.perf_counter()
                respuestas = await asyncio.gather(*[ejecutar_cypher(consultas[nombre])for nombre in seleccionadas],return_exceptions=True)

                tiempo_grupo = (time.perf_counter() - inicio_grupo) * 1000
                tiempos_grupo.append(tiempo_grupo)

                #----| PROCESAR RESULTADOS
                for nombre, respuesta in zip(seleccionadas,respuestas):

                    if nombre not in mediciones_concurrentes:
                        mediciones_concurrentes[nombre] = {'tiempos': [],'filas': 0}

                    if isinstance(respuesta, BaseException):
                        log_consultas.error(f'[NEO4J {escenario}] --> 'f'Error en {nombre}: {respuesta}')
                        continue

                    tiempo_ms, n_filas = respuesta
                    mediciones_concurrentes[nombre]['tiempos'].append(tiempo_ms)
                    mediciones_concurrentes[nombre]['filas'] = n_filas

            #----| ESTADÍSTICAS POR CONSULTA
            for nombre, datos in mediciones_concurrentes.items():
                tiempos = datos['tiempos']

                if not tiempos:
                    continue

                estadisticas = calcular_estadisticas(tiempos)

                guardar_resultado(resultados,modelo,'concurrente',escenario,usuarios_sim,nombre,len(tiempos),tiempos,datos['filas'],{})

                print(
                    f'[NEO4J {escenario}] {nombre}: '
                    f'media={estadisticas["media"]:.3f} ms, '
                    f'mediana={estadisticas["mediana"]:.3f} ms, '
                    f'desv=±{estadisticas["desviacion"]:.3f} ms'
                )

            #----| ESTADÍSTICAS DO GRUPO
            if tiempos_grupo:
                estadisticas_grupo = calcular_estadisticas( tiempos_grupo)
                media_grupo = estadisticas_grupo['media']

                guardar_resultado( resultados,modelo,'concurrente',escenario,usuarios_sim,'RESUMEN_GRUPO',len(tiempos_grupo),tiempos_grupo,0,None,round(media_grupo, 3))

                print( f'[NEO4J {escenario}] ' f'Tiempo medio del grupo: ' f'{media_grupo:.3f} ms')

    finally:
        await driver.close()

    ## -- ## -- | 3. EXPORTACIÓN AO CSV | -- ## -- ##
    ruta_csv = crear_ruta('resultados_sql.csv')
    columnas = ['modelo', 'modalidad', 'escenario', 'usuarios', 'consulta', 'parametros', 'media_ms', 'mediana_ms', 'desviacion_ms', 'repeticiones', 'filas', 'tiempo_grupo_ms' ]

    anteriores = []
    if os.path.exists(ruta_csv):

        with open(ruta_csv, 'r', newline='', encoding='utf-8') as archivo:

            lector = csv.DictReader(archivo)
            anteriores = [ fila for fila in lector if fila['modelo'] != 'neo4j']

    with open( ruta_csv, 'w', newline='', encoding='utf-8' ) as archivo:
        escritor = csv.DictWriter( archivo, fieldnames=columnas )
        escritor.writeheader()
        escritor.writerows( anteriores + resultados)

    log_consultas.info( '[NEO4J] --> Resultados exportados correctamente' )

    print(
        f'\n[NEO4J] Resultados guardados en {ruta_csv}'
    )

    return resultados


## -- ## -- ## -- ## --| CONSULTAS HBASE |-- ## -- ## -- ## -- ##
COLUMNAS_RESULTADOS = [
    'modelo', 'modalidad', 'escenario', 'usuarios', 'consulta',
    'parametros', 'media_ms', 'mediana_ms', 'desviacion_ms',
    'repeticiones', 'filas', 'tiempo_grupo_ms'
]

_HBASE_CP_CACHE = None


def _ruta_clases_hbase() -> str:
    if os.path.isabs(cf.HBASE_CLASES):
        return cf.HBASE_CLASES
    ruta_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(ruta_raiz, cf.HBASE_CLASES)


async def _obtener_hbase_cp() -> str:
    global _HBASE_CP_CACHE
    if _HBASE_CP_CACHE is not None:
        return _HBASE_CP_CACHE

    env_cp = os.environ.get("HBASE_CP")
    if env_cp:
        _HBASE_CP_CACHE = env_cp.strip()
        return _HBASE_CP_CACHE

    hbase_bin = os.path.join(cf.HBASE_HOME, "bin", "hbase")
    proceso_cp = await asyncio.create_subprocess_exec(
        hbase_bin,
        "classpath",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proceso_cp.communicate()
    if proceso_cp.returncode != 0:
        raise RuntimeError(
            f"Error al obtener classpath de HBase ({hbase_bin}): "
            f"{stderr.decode('utf-8', 'replace')}"
        )
    _HBASE_CP_CACHE = stdout.decode("utf-8").strip()
    return _HBASE_CP_CACHE


async def medir_ejecucion_hbase(nombre: str) -> float:
    hbase_cp = await _obtener_hbase_cp()
    clases_dir = _ruta_clases_hbase()
    classpath = f"{clases_dir}:{hbase_cp}" if hbase_cp else clases_dir

    entorno = os.environ.copy()
    entorno["JAVA_HOME"] = cf.HBASE_JAVA_HOME
    entorno["PATH"] = f"{cf.HBASE_JAVA_HOME}/bin:{entorno.get('PATH', '')}"

    java_bin = os.path.join(cf.HBASE_JAVA_HOME, "bin", "java")
    proceso = await asyncio.create_subprocess_exec(
        java_bin, "-cp", classpath, cf.HBASE_MAIN, nombre,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=entorno,
    )
    stdout, stderr = await proceso.communicate()

    if proceso.returncode != 0:
        raise RuntimeError(stderr.decode("utf-8", "replace"))

    for linea in stdout.decode("utf-8", "replace").splitlines():
        if linea.startswith("HBASE_TIEMPO_MS="):
            return float(linea.split("=", 1)[1])

    raise RuntimeError("No se encontro HBASE_TIEMPO_MS en la salida de Java")


async def consultas_hbase(
    consultas=cf.CONSULTAS_HBASE,
    repeticiones=REPETICIONES,
    usuarios_sim=USUARIOS_SIMULTANEOS,
    repeticion_conc=REPETICIONES_CONCURRENTES,
    seed=204406,
):
    if not consultas:
        log_consultas.warning('[HBASE] --> No hay consultas configuradas')
        return []

    modelo = 'hbase'
    resultados = []
    rng = random.Random(seed)

    print(f'\n{"=" * 60}')
    print('MODELO: HBASE')
    print(f'{"=" * 60}', flush=True)

    # 1. Secuencial aleatoria
    log_consultas.info('[HBASE] --> Inicio de ejecución secuencial')
    print('\n--- EJECUCIÓN SECUENCIAL ALEATORIA ---', flush=True)
    trabajos = [nombre for nombre in consultas for _ in range(repeticiones)]
    rng.shuffle(trabajos)
    mediciones = {}

    for nombre in trabajos:
        mediciones.setdefault(nombre, [])
        try:
            mediciones[nombre].append(await medir_ejecucion_hbase(nombre))
        except Exception as error:
            log_consultas.error(f'[HBASE SECUENCIAL] --> Error en {nombre}: {error}')

    for nombre, tiempos in mediciones.items():
        if not tiempos:
            continue
        est = calcular_estadisticas(tiempos)
        guardar_resultado(
            resultados, modelo, 'secuencial', 'aleatorio', 1,
            nombre, len(tiempos), tiempos, 0, {}
        )
        print(
            f'[HBASE SECUENCIAL] {nombre}: '
            f'media={est["media"]:.3f} ms, '
            f'mediana={est["mediana"]:.3f} ms, '
            f'desv=±{est["desviacion"]:.3f} ms',
            flush=True,
        )

    # 2. Concurrente (mismos 3 escenarios que Neo4j)
    escenarios = ['misma_consulta', 'consultas_diferentes', 'aleatorio']
    for idx, escenario in enumerate(escenarios):
        log_consultas.info(f'[HBASE CONCURRENTE] --> {escenario}')
        print(f'\n--- CONCURRENTE: {escenario} ---', flush=True)
        rng_esc = random.Random(seed + idx)
        mediciones_conc = {}
        tiempos_grupo = []

        for rep in range(repeticion_conc):
            if escenario == 'misma_consulta':
                seleccionadas = [consultas[rep % len(consultas)]] * usuarios_sim
            elif escenario == 'consultas_diferentes':
                seleccionadas = rng_esc.sample(consultas, min(usuarios_sim, len(consultas)))
            else:
                seleccionadas = [rng_esc.choice(consultas) for _ in range(usuarios_sim)]

            inicio_grupo = time.perf_counter()
            respuestas = await asyncio.gather(
                *[medir_ejecucion_hbase(n) for n in seleccionadas],
                return_exceptions=True,
            )
            tiempos_grupo.append((time.perf_counter() - inicio_grupo) * 1000)

            for nombre, resp in zip(seleccionadas, respuestas):
                if isinstance(resp, BaseException):
                    log_consultas.error(f'[HBASE {escenario}] --> Error en {nombre}: {resp}')
                    continue
                mediciones_conc.setdefault(nombre, []).append(resp)

        # Imprimir y guardar una sola vez al terminar el escenario
        for nombre, tiempos in mediciones_conc.items():
            if not tiempos:
                continue
            est = calcular_estadisticas(tiempos)
            guardar_resultado(
                resultados, modelo, 'concurrente', escenario, usuarios_sim,
                nombre, len(tiempos), tiempos, 0, {}
            )
            print(
                f'[HBASE {escenario}] {nombre}: '
                f'media={est["media"]:.3f} ms, '
                f'mediana={est["mediana"]:.3f} ms, '
                f'desv=±{est["desviacion"]:.3f} ms',
                flush=True,
            )

        if tiempos_grupo:
            media_grupo = calcular_estadisticas(tiempos_grupo)['media']
            guardar_resultado(
                resultados, modelo, 'concurrente', escenario, usuarios_sim,
                'RESUMEN_GRUPO', len(tiempos_grupo), tiempos_grupo, 0, None,
                round(media_grupo, 3),
            )
            print(
                f'[HBASE {escenario}] Tiempo medio del grupo: {media_grupo:.3f} ms',
                flush=True,
            )

    # 3. Exportar conservando el resto de modelos
    ruta_csv = crear_ruta('resultados_sql.csv')
    anteriores = []
    if os.path.exists(ruta_csv):
        with open(ruta_csv, 'r', newline='', encoding='utf-8') as archivo:
            anteriores = [
                fila for fila in csv.DictReader(archivo)
                if fila.get('modelo') != modelo
            ]
    with open(ruta_csv, 'w', newline='', encoding='utf-8') as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_RESULTADOS)
        escritor.writeheader()
        escritor.writerows(anteriores + resultados)

    log_consultas.info('[HBASE] --> Resultados exportados correctamente')
    print(f'\n[HBASE] Resultados guardados en {ruta_csv}', flush=True)
    return resultados
