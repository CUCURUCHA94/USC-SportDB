## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import logger, log_rel, log_ext, log_cit, log_main, log_consultas
import postgres as pg
import consultas as cs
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



'main_total': Tiempo total de ejecución del programa

"""


## -- ## -- ## -- ## --| FUNCIONES |-- ## -- ## -- ## -- ##
#----| Inicializar las bases de datos
async def inicializardb_total(pool: asyncpg.Pool):
    await pg.inicializardb_sh(pool)
    log_main.info('[BD] --> Tablas LOGS inicializadas con éxito')
    await pg.inicializardb_rel(pool)
    log_main.info('[BD] --> Tablas RELACIONAL inicializadas con éxito')
    await pg.inicializardb_ext(pool)
    log_main.info('[BD] --> Tablas EXTENDIDO inicializadas con éxito')
    await pg.inicializardb_cit(pool)
    log_main.info('[BD] --> Tablas DISTRIBUIDO inicializadas con éxito')

#----| Importar los datos
async def importarcsv_total(pool: asyncpg.Pool) -> None:
    ruta_src = os.path.dirname(os.path.abspath(__file__))
    ruta_raiz = os.path.dirname(ruta_src)
    ruta_data = os.path.join(ruta_raiz, 'data')

    # Define el orden estricto para cada modelo según sus claves foráneas
    orden_relacional = [
        'campus.csv', 'instalacion.csv', 'usuario.csv', 'monitor.csv', 
        'deportista.csv', 'disciplina.csv', 'actividad.csv', 
        'material.csv', 'inscripcion.csv', 'utiliza.csv']
    
    orden_extendido = []
    
    orden_distribuido = []

    # Diccionario: { 'esquema': ('ruta', logger, lista_archivos) }
    rutas_importacion = {
        'relacional': (os.path.join(ruta_data, 'relacional'), log_rel, orden_relacional),
        'extendido': (os.path.join(ruta_data, 'extendido'), log_ext, orden_extendido),
        'distribuido': (os.path.join(ruta_data, 'distribuido'), log_cit, orden_distribuido)}

    for esquema, (ruta_carpeta, log_mod, orden) in rutas_importacion.items():
        await pg.cargarcsv(pool, ruta_carpeta, esquema, log_mod, orden)
        log_main.info(f'[IMPORT] --> "{esquema}" cargado con éxito')
        


## -- ## -- ## -- ## --| MAIN |-- ## -- ## -- ## -- ##
async def main():
    t_inicio_total = time.perf_counter()
    #----| Crear el pool que utilizaremos
    pool = await pg.crear_pool()
    if not pool:
        log_main.error('[POOL] --> No se pudo conectar a PostgreSQL.')
        return
    
    try:
        # #----| INICIALIZACION DE BD (Comentar luego)
        # t1 = time.perf_counter()
        # await inicializardb_total(pool)
        # tiempos['iniciardb'] = time.perf_counter()-t1
        # log_main.info('[BD] --> Bases de datos inicializadas con éxito')

    
        # #----| IMPORTADO DE DATOS (Comentar luego)
        # t_import = time.perf_counter()
        # await importarcsv_total(pool)
        # tiempos['importar'] = time.perf_counter() - t_import


        #----| CONSULTAS SQL
        t_consultas = time.perf_counter()
        await cs.consultas_sql(pool)
        tiempos["consultas_sql"] = time.perf_counter() - t_consultas








    except Exception as e: 
        log_main.error(f'[MAIN] --> Error al inicializar BD: {e}')
        return
    finally:
        await pool.close()
        log_main.info('[POOL] --> Pool cerrado correctamente al finalizar el programa.')






    #TODO: Hacer tiempos bonitos
    tiempos['main_total'] = time.perf_counter() - t_inicio_total
    for clave, valor in tiempos.items():
        print(f'{clave} : {valor:.4f} s')

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())