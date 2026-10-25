## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logs import logger, log_rel, log_ext, log_cit
from typing import Optional
import asyncio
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

#----| Inicializar TEST
async def inicializardb_test(pool: asyncpg.Pool) -> None:
    """
    Lee y ejecuta el archivo schema_rel.sql directamente en la base de datos.
    """
    try:
        #1. Localizar la ruta del archivo relacional.sql
        # 1. Localizar la ruta del archivo SQL
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        rutaSQL = os.path.join(ruta_raiz, 'data', 'test_schema.sql')
        #2. Leer el contenido del archivo SQL como texto
        with open(rutaSQL, mode='r', encoding='utf-8') as f:
            esquemaRelacional = f.read()

        #3. Ejecutarlo todo de golpe en una sola transacción
        async with pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(esquemaRelacional)
        logger.info('[INIT] --> Esquema TEST ejecutado y tablas creadas con éxito.')
    except Exception as e: logger.error(f'[INIT] --> Error al ejecutar test_schema.sql: {e}')

#----| Inicializar RELACIONAL
async def inicializardb_rel(pool: asyncpg.Pool) -> None:
    """
    Lee y ejecuta el archivo schema_rel.sql directamente en la base de datos.
    """
    try:
        #1. Localizar la ruta del archivo schema_rel.sql
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_rel.sql')      
        #2. Leer el contenido del archivo SQL como texto
        with open(rutaSQL, mode='r', encoding='utf-8') as f:
            esquemaRelacional = f.read()

        #3. Ejecutarlo todo de golpe en una sola transacción
        async with pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(esquemaRelacional)
        log_rel.info('[INIT] --> Esquema RELACIONAL ejecutado y tablas creadas con éxito.')
    except Exception as e: log_rel.error(f'[INIT] --> Error al ejecutar schema_rel.sql: {e}')

#----| Inicializar EXTENDIDO
async def inicializardb_ext(pool: asyncpg.Pool) -> None:
    """
    Lee y ejecuta el archivo schema_ext.sql directamente en la base de datos.
    """
    try:
        #1. Localizar la ruta del archivo schema_ext.sql
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_ext.sql')   
        #2. Leer el contenido del archivo SQL como texto
        with open(rutaSQL, mode='r', encoding='utf-8') as f:
            esquemaExtendido = f.read()

        #3. Ejecutarlo todo de golpe en una sola transacción
        async with pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(esquemaExtendido)
        log_ext.info('[INIT] --> Esquema EXTENDIDO ejecutado y tablas creadas con éxito.')
    except Exception as e: log_ext.error(f'[INIT] --> Error al ejecutar schema_ext.sql: {e}')

#----| Inicializar DISTRIBUIDO
async def inicializardb_cit(pool: asyncpg.Pool) -> None:
    """
    Lee y ejecuta el archivo schema_cit.sql directamente en la base de datos.
    """
    try:
        #1. Localizar la ruta del archivo schema_cit.sql
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        rutaSQL = os.path.join(ruta_raiz, 'data', 'schema_cit.sql') 
        #2. Leer el contenido del archivo SQL como texto
        with open(rutaSQL, mode='r', encoding='utf-8') as f:
            esquemaDistribuido = f.read()

        #3. Ejecutarlo todo de golpe en una sola transacción
        async with pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(esquemaDistribuido)
        log_cit.info('[INIT] --> Esquema DISTRIBUIDO ejecutado y tablas creadas con éxito.')
    except Exception as e: log_cit.error(f'[INIT] --> Error al ejecutar schema_cit.sql: {e}')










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
        await inicializardb_test(pool)
        print('2. Finalizado: Revisa los ficheros .log y la tabla logs.logs.')
    finally:
        #4. Cerrar el pool al terminar el test
        await pool.close()
        logger.info('[POOL] --> Pool cerrado correctamente tras el test.')
        await asyncio.sleep(1)

if __name__ == '__main__':
    asyncio.run(test_postgres())