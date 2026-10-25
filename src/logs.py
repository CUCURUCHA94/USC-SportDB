## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logging.handlers import QueueHandler, QueueListener
import psycopg2
import logging
import config #Datos de la BD
import atexit
import queue
import os

#----| Cola para los logs
log_queue = queue.Queue(-1)

## -- ## -- ## -- ## --| Funciones |-- ## -- ## -- ## -- ##
#----|Handler para persistencia en PostgreSQL
class PostgresHandler(logging.Handler):
    """
    Handler de logging personalizado para la persistencia en PostgreSQL.
    Diseñado para ejecutarse dentro de un QueueListener en un hilo separado.
    """
    def __init__(self) -> None:
        super().__init__()

#----| Insertar el log
    def emit(self, record: logging.LogRecord) -> None:
        try:
            #Conexión síncrona efímera exclusiva para el hilo de logs
            with psycopg2.connect(
                host=config.DB_HOST,
                port=config.DB_PORT,
                dbname=config.DB_NAME,
                user=config.DB_USER,
                password=config.DB_PASSWORD
            ) as conn:
                with conn.cursor() as cursor:
                    query = '''INSERT INTO logs.logs (nivel, modulo, mensaje) 
                                VALUES (%s, %s, %s);'''
                    cursor.execute(query, (record.levelname, record.name, record.getMessage()))
                    # El bloque 'with conn' realiza el commit y cierre de forma automática
                    
        except Exception as e:
            #Prevención de recursividad infinita en caso de fallo de BD
            print(f'[FALLO_LOG] --> Error escribiendo en PostgreSQL: {e}')

#----|Iniciar el Listener único en segundo plano
_pg_handler = PostgresHandler()
_listener = QueueListener(log_queue, _pg_handler)
_listener.start()

#----| Registro del cierre automático al apagar el script
atexit.register(_listener.stop)

#----|LOGGER
def MiLoggerPersonalizado(nombreLogger: str, archivoLog: str) -> logging.Logger:
    """
    Configura y retorna un motor de logging con persistencia híbrida (Archivo local mas BD).
    
    Implementa un sistema de colas (Queueing) para asegurar que las operaciones de 
    escritura no bloqueen el bucle de eventos del bot. 

    Args:
        - nombreLogger (str): Identificador único del módulo.
        - archivoLog (str): Nombre del fichero físico (.log).
        - carpetaBot (str): Nombre de la carpeta de los logs.

    Return:
        - logging.Logger: Instancia configurada y tipada.
    """

    logger: logging.Logger = logging.getLogger(nombreLogger)
    #1. Prevención de duplicidad de Handlers
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        #2. Gestión de Rutas y Directorios
        ruta_src = os.path.dirname(os.path.abspath(__file__))
        ruta_raiz = os.path.dirname(ruta_src)
        ruta_logs = os.path.join(ruta_raiz, 'logs')
        if not os.path.exists(ruta_logs):
            os.makedirs(ruta_logs)
        rutaArchivo = os.path.join(ruta_logs, archivoLog)
        
        #3. Definición de Formatos y Encodings y handler
        formatter: logging.Formatter = logging.Formatter('%(asctime)s:%(levelname)s:%(name)s: %(message)s')
        fileHandler: logging.FileHandler = logging.FileHandler(rutaArchivo, encoding='utf-8')
        fileHandler.setFormatter(formatter)
        logger.addHandler(fileHandler)

        #4. Configuración del Sistema de Colas (Asincronía)
        queue_handler = QueueHandler(log_queue)
        logger.addHandler(queue_handler)
        
    return logger

## -- ## -- ## -- ## --| TEST RAPIDO |-- ## -- ## -- ## -- ##
if __name__ == '__main__':
    import time
    print('1. Conexión directa a PostgreSQL')
    try:
        with psycopg2.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            dbname=config.DB_NAME,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            connect_timeout=5
        ) as test_conn:
            with test_conn.cursor() as cur:
                cur.execute('SELECT 1;')
                resultado = cur.fetchone() #Devuelve uno
                print(f'[OK] --> Conexión exitosa a la BD (Respuesta: {resultado[0]}).') #type: ignore
    except Exception as e:
        print(f'[ERROR] --> No se pudo conectar a PostgreSQL: {e}')

    print('\n2. Probando escritura del Logger')
    log_test = MiLoggerPersonalizado('TestModulo', 'test_ejecucion.log')
    log_test.info('[TEST_INFO] --> Funciona.')
    log_test.warning('[TEST_WARNING] --> Funciona.')
    time.sleep(1)
    print("[OK] Logs enviados a la cola. Revisa el archivo local y la tabla 'logs.logs'.")