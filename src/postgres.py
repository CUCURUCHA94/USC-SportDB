## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import logger
from typing import Optional
import asyncio
import logging
import asyncpg
import config
import os

#----| Obtener configuración
dbHost = config.DB_HOST
dbPort = int(config.DB_PORT)
dbName = config.DB_NAME
dbUser = config.DB_USER
dbPassword = config.DB_PASSWORD

## -- ## -- ## -- ## --| FUNCIONES |-- ## -- ## -- ## -- ##
#----| Crear Pool
async def crear_pool() -> Optional[asyncpg.Pool]:
    """
    Establece, configura y retorna un Pool de conexiones asíncronas a PostgreSQL.
    """

    if not all([dbHost, dbPort, dbName, dbUser, dbPassword]):
        logger.error('[POOL] --> Faltan variables obligatorias en config.py.')
        return None
    try:
        pool = await asyncpg.create_pool(
            host=dbHost,
            port=dbPort,
            database=dbName,
            user=dbUser,
            password=dbPassword,
            min_size=1,
            max_size=10)
        logger.info('[POOL] --> Pool asíncrono con PostgreSQL establecido con éxito.')
        return pool
    
    except Exception as e:
        logger.error(f'[POOL] --> Fallo al conectar con el servidor PostgreSQL: {e}')
        return None
    

## -- ## -- ## -- ## --| INICIALIZAR DB |-- ## -- ## -- ## -- ##
#----| Inicializar la base de datos compartida
async def inicializardb_sh(pool: asyncpg.Pool) -> None:
    """ 
    Verifica y crea automáticamente el esquema logs y su tabla 
    si no existen en la base de datos PostgreSQL.
    """
    try:
        async with pool.acquire() as conn:
            async with conn.transaction():
                #1. Crear el esquema si no existe
                await conn.execute('CREATE SCHEMA IF NOT EXISTS logs;')
                
                #2. Crear la tabla logs
                await conn.execute('''
                    CREATE TABLE IF NOT EXISTS logs.logs (
                        id SERIAL PRIMARY KEY,
                        fecha TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                        nivel VARCHAR(50),
                        modulo VARCHAR(100),
                        mensaje TEXT
                    );
                ''')
        logger.info('[INIT] --> Esquema y tabla de LOGS verificados correctamente.')
    except Exception as e: logger.error(f'[INIT] --> Fallo al inicializar la tabla de logs: {e}')
#----| Inicializar las bases de datos de los distitnos esquemas.
async def inicializar_db(pool: asyncpg.Pool, nombreArchivo: str, nombreEsquema: str, logger: logging.Logger) -> None:
    """
    Función que lee y ejecuta los archivos schema.sql directamente sobre la base de datos
    Permite reutilizarla llamandola con distitnos parametros simplificando el código.

    Args:
        - pool (asyncpg.Pool): El pool de la base de datos
        - nombreArchivo (str): nombre del archivo del esquema.
        - nombreEsquema (str): Nombre del esquema de la bd
        - logger (logging.Logger): Logger personalizado del modulo que se cargará
    """
    try:
        #1. Localizar la ruta del archivo SQL
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        rutaSQL = os.path.join(ruta_raiz, 'esquema', nombreArchivo)
        #2. Leer el contenido del archivo SQL como texto
        with open(rutaSQL, mode='r', encoding='utf-8') as f:
            esquema = f.read()
        #3. Ejecutarlo todo de golpe en una sola transacción
        async with pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(esquema)     
        logger.info(f'[INIT] --> Esquema {nombreEsquema} ejecutado y tablas creadas con éxito.')
    except Exception as e: logger.error(f'[INIT] --> Error al ejecutar {nombreArchivo}: {e}')


## -- ## -- ## -- ## --| IMPORTADO DE DATOS |-- ## -- ## -- ## -- ##
#----| Importar datos desde CSV
async def cargarcsv(pool: asyncpg.Pool, ruta_carpeta: str, nombre_esquema: str, logger_modulo, archivos_ordenados: list) -> None:
    """
    Inyecta de forma los datos de archivos .csv en la base de datos utilizando 
    el comando nativo COPY de PostgreSQL. Procesa únicamente los archivos indicados 
    en la lista de orden  para garantizar las referencias.
    """
    if not os.path.exists(ruta_carpeta):
        logger_modulo.warning(f'[IMPORT] --> La carpeta no existe: {ruta_carpeta}')
        return
        
    for archivo in archivos_ordenados:
        nombre_tabla = archivo[:-4]
        ruta_csv = os.path.join(ruta_carpeta, archivo)
        
        if not os.path.exists(ruta_csv):
            # Si un archivo de la lista no existe en esta carpeta, simplemente lo salta
            continue

        try:
            async with pool.acquire() as conn:
                await conn.copy_to_table(
                    table_name=nombre_tabla,
                    schema_name=nombre_esquema,
                    source=ruta_csv,
                    format='csv',
                    header=True,
                    delimiter=','
                )
            logger_modulo.info(f'[IMPORT] --> Tabla {nombre_esquema}.{nombre_tabla} cargada con éxito.')    
        except Exception as e:
            logger_modulo.error(f'[IMPORT] --> Fallo al importar {archivo} en {nombre_esquema}.{nombre_tabla}: {e}')
    async with pool.acquire() as conn:
        await conn.execute("ANALYZE relacional.usuario;")
        await conn.execute("ANALYZE relacional.instalacion;")
        await conn.execute("ANALYZE relacional.campus;")
        await conn.execute("ANALYZE relacional.actividad;")
        await conn.execute("ANALYZE relacional.disciplina;")

#----| Importar datos hasta el citus
async def importar_citus(pool: asyncpg.Pool, nombreArchivo: str, nombreEsquema: str, logger) -> None:
    """
    Se encarga de importar los datos para el modelo distribuido de citus.
    Además, se encarga de configurar los workers y repartir las tablas
    segun el archivo de configuración propio para cada modelo

    Similar a la funcion de inicializar_db pero con impresión por pantalla
    para poder ver la distribucion de los datos. Además, separa las transacciones
    a partir del ; para tenerlas individuales (para)

    Args:
        - pool (asyncpg.Pool): El pool de la base de datos
        - nombreArchivo (str): nombre del archivo del esquema.
        - nombreEsquema (str): Nombre del esquema de la bd
        - logger (logging.Logger): Logger personalizado del modulo que se cargará
    """
    try:
        #1. Localizar la ruta del archivo schema_col.sql
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        rutaSQL = os.path.join(ruta_raiz, 'esquema', nombreArchivo) 
        #2. Leer el contenido del archivo SQL como texto
        with open(rutaSQL, mode='r', encoding='utf-8') as f:
            esquemaColumnar = f.read()
        #3. Separar por transacciones
        sentencias = [s.strip() for s in esquemaColumnar.split(';') if s.strip()]
        #4. Ejecutarlas una a una
        async with pool.acquire() as conn:
            for num, sentencia in enumerate(sentencias, start=1):
                try:
                    await conn.execute(sentencia + ';')
                    logger.info(f'[SQL {num}/{len(sentencias)}] OK')
                except Exception:
                    logger.exception(f'[SQL {num}/{len(sentencias)}] ERROR:\n{sentencia}')
                    raise
            nodos = await conn.fetch('SELECT * FROM pg_dist_node;')
            tablas = await conn.fetch('SELECT * FROM citus_tables;')
            shards = await conn.fetch('SELECT * FROM citus_shards;')
            test = await conn.fetch('SELECT * FROM distribuido.monitor LIMIT 5;')
            print(f'{len(nodos)} nodos activos, {len(tablas)} tablas distribuidas, '
                    f'{len(shards)} shards.')
            print(f'TEST DE DATOS INSERTADOS\n{test}')
        logger.info(f'[IMPORT] --> Datos del modelo {nombreEsquema} importados.')
    except Exception:
        logger.exception(f'[INIT] --> Error al ejecutar {nombreArchivo}')
        raise


## -- ## -- ## -- ## --| REFACTORIZADO |-- ## -- ## -- ## -- ##
#Version antigua de código refactorizado por si acaso
# #----| Inicializar TEST
# async def inicializardb_test(pool: asyncpg.Pool) -> None:
#     """
#     Lee y ejecuta el archivo schema_rel.sql directamente en la base de datos.
#     """
#     try:
#         #1. Localizar la ruta del archivo relacional.sql
#         # 1. Localizar la ruta del archivo SQL
#         ruta_src = os.path.dirname(os.path.abspath(__file__))
#         ruta_raiz = os.path.dirname(ruta_src)
#         rutaSQL = os.path.join(ruta_raiz, 'data', 'test_schema.sql')
#         #2. Leer el contenido del archivo SQL como texto
#         with open(rutaSQL, mode='r', encoding='utf-8') as f:
#             esquemaRelacional = f.read()

#         #3. Ejecutarlo todo de golpe en una sola transacción
#         async with pool.acquire() as conn:
#             async with conn.transaction():
#                 await conn.execute(esquemaRelacional)
#         logger.info('[INIT] --> Esquema TEST ejecutado y tablas creadas con éxito.')
#     except Exception as e: logger.error(f'[INIT] --> Error al ejecutar test_schema.sql: {e}')
# #----| Inicializar RELACIONAL
# async def inicializardb_rel(pool: asyncpg.Pool) -> None:
#     """
#     Lee y ejecuta el archivo schema_rel.sql directamente en la base de datos.
#     """
#     try:
#         #1. Localizar la ruta del archivo schema_rel.sql
#         ruta_src = os.path.dirname(os.path.abspath(__file__))
#         ruta_raiz = os.path.dirname(ruta_src)
#         rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_rel.sql')      
#         #2. Leer el contenido del archivo SQL como texto
#         with open(rutaSQL, mode='r', encoding='utf-8') as f:
#             esquemaRelacional = f.read()

#         #3. Ejecutarlo todo de golpe en una sola transacción
#         async with pool.acquire() as conn:
#             async with conn.transaction():
#                 await conn.execute(esquemaRelacional)
#         log_rel.info('[INIT] --> Esquema RELACIONAL ejecutado y tablas creadas con éxito.')
#     except Exception as e: log_rel.error(f'[INIT] --> Error al ejecutar schema_rel.sql: {e}')
# #----| Inicializar EXTENDIDO
# async def inicializardb_ext(pool: asyncpg.Pool) -> None:
#     """
#     Lee y ejecuta el archivo schema_ext.sql directamente en la base de datos.
#     """
#     try:
#         #1. Localizar la ruta del archivo schema_ext.sql
#         ruta_src = os.path.dirname(os.path.abspath(__file__))
#         ruta_raiz = os.path.dirname(ruta_src)
#         rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_ext.sql')   
#         #2. Leer el contenido del archivo SQL como texto
#         with open(rutaSQL, mode='r', encoding='utf-8') as f:
#             esquemaExtendido = f.read()

#         #3. Ejecutarlo todo de golpe en una sola transacción
#         async with pool.acquire() as conn:
#             async with conn.transaction():
#                 await conn.execute(esquemaExtendido)
#         log_ext.info('[INIT] --> Esquema EXTENDIDO ejecutado y tablas creadas con éxito.')
#     except Exception as e: log_ext.error(f'[INIT] --> Error al ejecutar schema_ext.sql: {e}')
# #----| Inicializar DISTRIBUIDO
# async def inicializardb_cit(pool: asyncpg.Pool) -> None:
#     """
#     Lee y ejecuta el archivo schema_cit.sql directamente en la base de datos.
#     """
#     try:
#         #1. Localizar la ruta del archivo schema_cit.sql
#         ruta_src = os.path.dirname(os.path.abspath(__file__))
#         ruta_raiz = os.path.dirname(ruta_src)
#         rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_cit.sql') 
#         #2. Leer el contenido del archivo SQL como texto
#         with open(rutaSQL, mode='r', encoding='utf-8') as f:
#             esquemaDistribuido = f.read()

#         #3. Ejecutarlo todo de golpe en una sola transacción
#         async with pool.acquire() as conn:
#             async with conn.transaction():
#                 await conn.execute(esquemaDistribuido)
#         log_cit.info('[INIT] --> Esquema DISTRIBUIDO ejecutado y tablas creadas con éxito.')
#     except Exception as e: log_cit.error(f'[INIT] --> Error al ejecutar schema_cit.sql: {e}')
# #----| Inicializar COLUMNAR
# async def inicializardb_col(pool: asyncpg.Pool) -> None:
#     """
#     Lee y ejecuta el archivo schema_col.sql directamente en la base de datos.
#     """
#     try:
#         #1. Localizar la ruta del archivo schema_col.sql
#         ruta_src = os.path.dirname(os.path.abspath(__file__))
#         ruta_raiz = os.path.dirname(ruta_src)
#         rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_cit.sql') 
#         #2. Leer el contenido del archivo SQL como texto
#         with open(rutaSQL, mode='r', encoding='utf-8') as f:
#             esquemaColumnar = f.read()

#         #3. Ejecutarlo todo de golpe en una sola transacción
#         async with pool.acquire() as conn:
#             async with conn.transaction():
#                 await conn.execute(esquemaColumnar)
#         log_col.info('[INIT] --> Esquema COLUMNAR ejecutado y tablas creadas con éxito.')
#     except Exception as e: log_col.error(f'[INIT] --> Error al ejecutar schema_col.sql: {e}')


## -- ## -- ## -- ## --| TEST |-- ## -- ## -- ## -- ##
async def test_postgres() -> None:
    print('1. Iniciando prueba de conexión y esquemas...')
    #1. Crear el pool
    pool = await crear_pool()
    if not pool:
        print('--> Test cancelado: No se pudo conectar a PostgreSQL.')
        return
    try:
        #2. Inicializar el esquema común de logs
        await inicializardb_sh(pool)
        #3. Ejecutar los esquemas
        await inicializar_db(pool, 'test_rel.sql', 'TEST', logger)
        print('2. Finalizado: Revisa los ficheros .log y la tabla logs.logs.')
    finally:
        #4. Cerrar el pool al terminar el test
        await pool.close()
        logger.info('[POOL] --> Pool cerrado correctamente tras el test.')
        await asyncio.sleep(1)

if __name__ == '__main__':
    asyncio.run(test_postgres())
