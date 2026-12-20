## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from importar_neo4j import importar_neo4j
from logs import log_rel, log_ext, log_cit, log_main, log_col
import postgres as pg
import consultas as cs
import consultas_mongodb as cm
import analisis as an
import asyncpg
import asyncio
import time
import os

## -- ## -- ## -- ## --| VARIABLES |-- ## -- ## -- ## -- ##
tiempos = {}
"""

'iniciardb': Tiempo que se tarda en inicializar todas las bases de datos
'importar': Tiempo que se tarda en importar todos los datos
'consultas_rel': Tiempo que se tarda en realizar las consultas en el modelo relacional
'consultas_ext': Tiempo que se tarda en relizar las consultas en el modelo extendido
'consultas_cit': Tiempo que se tarda en relizar las consultas en el modelo distribuído
'importar_neo4j': Tiempo que se tarda en importar los datos a Neo4j (ejecuta importar.cypher vía docker exec cypher-shell)
'consultas_sql': Tiempo que se tarda en ejecutar las consultas SQL (relacional, distribuido y columnar) en secuencial y concurrente, y exportar los resultados a CSV
'consultas_neo4j': Tiempo que se tarda en ejecutar las consultas Cypher en Neo4j (secuencial y concurrente) y añadirlas al CSV de resultados
'graficas': Tiempo que se tarda en generar las gráficas a partir del CS
'main_total': Tiempo total de ejecución del programa
"""


## -- ## -- ## -- ## --| FUNCIONES |-- ## -- ## -- ## -- ##
#----| Inicializar las bases de datos
async def inicializardb_total(pool: asyncpg.Pool):
    await pg.inicializardb_sh(pool)
    log_main.info('[BD] --> Tablas LOGS inicializadas con éxito')
    await pg.inicializar_db(pool, 'schema_rel.sql', 'RELACIONAL', log_rel)
    log_main.info('[BD] --> Tablas RELACIONAL inicializadas con éxito')
    await pg.inicializar_db(pool, 'schema_cit.sql', 'DISTRIBUIDO', log_cit)
    log_main.info('[BD] --> Tablas DISTRIBUIDO inicializadas con éxito')
    await pg.inicializar_db(pool, 'schema_col.sql', 'COLUMNAR', log_col)
    log_main.info('[BD] --> Tablas COLUMNAR inicializadas con éxito')

#----| Importar los datos
async def importar_total(pool: asyncpg.Pool) -> None:
    #----| Importar RELACIONAL
    #Ruta hacia la carpeta de data
    ruta_src = os.path.dirname(os.path.abspath(__file__))
    ruta_raiz = os.path.dirname(ruta_src)
    ruta_data = os.path.join(ruta_raiz, 'data')
    #Orden de importacion de los csv
    orden_csv = [
        'campus.csv', 'instalacion.csv', 'usuario.csv', 'monitor.csv', 
        'deportista.csv', 'disciplina.csv', 'actividad.csv', 
        'material.csv', 'inscripcion.csv', 'utiliza.csv']
    #Diccionario: { 'esquema': ('ruta', logger, lista_archivos) }
    ruta_csv = {'relacional': (os.path.join(ruta_data, 'relacional'), log_rel, orden_csv)}
    for esquema, (ruta_carpeta, log_mod, orden) in ruta_csv.items():
        await pg.cargarcsv(pool, ruta_carpeta, esquema, log_mod, orden)
        log_main.info(f'[IMPORT] --> "{esquema.upper()}" cargado con éxito')
    #----| Importar DISTRIBUIDO y COLUMNAR
    await pg.importar_citus(pool, 'config_cit.sql', 'DISTRIBUIDO', log_cit)
    log_main.info(f'[IMPORT] --> "DISTRIBUIDO" cargado con éxito')
    await pg.importar_citus(pool, 'config_col.sql', 'COLUMNAR', log_col)
    log_main.info(f'[IMPORT] --> "COLUMNAR" cargado con éxito')
    #----| Importar NEO
    await importar_neo4j()



## -- ## -- ## -- ## --| MAIN |-- ## -- ## -- ## -- ##
async def main():
    t_inicio_total = time.perf_counter()
    #----| Crear el pool que utilizaremos
    pool = await pg.crear_pool()

    if not pool:
        log_main.error('[POOL] --> No se pudo conectar a PostgreSQL.')
        return

    try:
        #----| INICIALIZACION DE BD (Comentar luego)
        t1 = time.perf_counter()
        await inicializardb_total(pool)
        tiempos['iniciardb'] = time.perf_counter()-t1
        log_main.info('[BD] --> Bases de datos inicializadas con éxito')

        #----| IMPORTADO DE DATOS (Comentar luego)
        t_import = time.perf_counter()
        await importar_total(pool)
        tiempos['importar'] = time.perf_counter() - t_import

        #----| MODELO EXTENDIDO
        tex = time.perf_counter()
        await pg.inicializar_db(pool, 'schema_ext.sql', 'EXTENDIDO', log_ext)
        log_main.info('[BD] --> Tablas EXTENDIDO inicializadas con éxito')
        await pg.inicializar_db(pool, 'schema_ext_json.sql', 'JSON', log_ext)
        log_main.info('[BD] --> Tablas JSON inicializadas con éxito')
        tiempos['iniciar_ex'] = time.perf_counter()-tex
        log_main.info('[BD] --> Bases de datos extendida inicializadas con éxito')


        #----| CONSULTAS SQL
        t_consultas = time.perf_counter()
        await cs.consultas_sql(pool)
        tiempos["consultas_sql"] = time.perf_counter() - t_consultas

        #----| CONSULTAS NEO4J
        t_neo4j = time.perf_counter()
        await cs.consultas_neo4j()
        tiempos["consultas_neo4j"] = time.perf_counter() - t_neo4j


        #----| CONSULTAS MONGODB
        t_mongodb = time.perf_counter()
        await cm.consultas_mongodb()
        tiempos["consultas_mongodb"] = time.perf_counter() - t_mongodb


        #----| CONSULTAS HBASE
        t_hbase = time.perf_counter()
        await cs.consultas_hbase()
        tiempos["consultas_hbase"] = time.perf_counter() - t_hbase


        #----| GRAFICAS DEL CSV
        t_graficas = time.perf_counter()
        script_dir = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(script_dir)
        csv_path = os.path.normpath(os.path.join(ruta_raiz, 'consultas', 'resultados_sql.csv'))
        carpeta_salida = os.path.normpath(os.path.join(ruta_raiz, 'data', 'graficas'))
        an.generar_graficas(csv_path=csv_path, carpetaSalida=carpeta_salida)
        tiempos["graficas"] = time.perf_counter() - t_graficas

    except Exception as e:
        import traceback
        traceback.print_exc()
        log_main.error(f'[MAIN] --> Error: {e}')
        return

    finally:
        await pool.close()
        log_main.info('[POOL] --> Pool cerrado correctamente al finalizar el programa.')

    #----| IMPRIMIR TIEMPOS
    tiempos['main_total'] = time.perf_counter() - t_inicio_total
    for clave, valor in tiempos.items():
        print(f'{clave} : {valor:.4f} s')

if __name__ == '__main__':
    import asyncio
    asyncio.run(main()) 
