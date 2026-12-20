## -- ## -- ## -- ## --| IMPORTAR |-- ## -- ## -- ## -- ##
from logging.handlers import QueueHandler, QueueListener
from typing import Optional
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
        self.conn: Optional[psycopg2.extensions.connection] = None

    #----| Obtener Conexión
    def _obtener_conexion(self) -> psycopg2.extensions.connection:
        """Devuelve la conexión activa o abre una nueva con timeout de seguridad."""
        if self.conn is None or self.conn.closed != 0:
            self.conn = psycopg2.connect(
                host=config.DB_HOST,
                port=int(config.DB_PORT),
                dbname=config.DB_NAME,
                user=config.DB_USER,
                password=config.DB_PASSWORD,
                connect_timeout=3  # Evita que el hilo se congele si la BD no responde
            )
            self.conn.autocommit = True  # Inserciones directas sin transacciones manuales
            # Crear esquema y tabla de logs si no existen (para que los logs funcionen desde el inicio)
            with self.conn.cursor() as cursor:
                cursor.execute('CREATE SCHEMA IF NOT EXISTS logs;')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS logs.logs (
                        id SERIAL PRIMARY KEY,
                        fecha TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                        nivel VARCHAR(50),
                        modulo VARCHAR(100),
                        mensaje TEXT
                    );
                ''')
        return self.conn    

    #----| Insertar el log
    def emit(self, record: logging.LogRecord) -> None:
        try:
            #Consumir el registro actual + acumulados
            registros = [record]
            while not log_queue.empty():
                try:
                    item = log_queue.get_nowait()
                    if item is None:
                        #Devolver None para que QueueListener sepa que debe parar
                        log_queue.put_nowait(None)
                        break
                    registros.append(item)
                except queue.Empty: break
            #UTilizar conexion existente
            conn = self._obtener_conexion()
            with conn.cursor() as cursor:
                query = '''INSERT INTO logs.logs (nivel, modulo, mensaje) 
                            VALUES (%s, %s, %s);'''
                datos = [(r.levelname, r.name, r.getMessage()) for r in registros]
                cursor.executemany(query, datos)
                    
        except Exception as e:
            #Si falla la inserción, forzamos el reset de la conexión para el siguiente intento
            if self.conn and not self.conn.closed:
                try: self.conn.close()
                except Exception: pass
            self.conn = None
            print(f'[FALLO_LOG] --> Error escribiendo en PostgreSQL: {e}')
    
    #----| Cerrar conexión
    def close(self) -> None:
        if self.conn and not self.conn.closed:
            try: self.conn.close()
            except Exception: pass
        super().close()

#----|Iniciar el Listener único en segundo plano
_postgres_logs_enabled = os.environ.get('MONGO_ONLY') != '1'
_pg_handler = PostgresHandler() if _postgres_logs_enabled else None
_listener = QueueListener(log_queue, _pg_handler) if _pg_handler else None
if _listener:
    _listener.start()
#----| Cierre automático al apagar el script
def _cerrar_todo():
    if _listener:
        _listener.stop()
    if _pg_handler:
        _pg_handler.close()
atexit.register(_cerrar_todo)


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
        if _postgres_logs_enabled:
            queue_handler = QueueHandler(log_queue)
            logger.addHandler(queue_handler)
        
    return logger


## -- ## -- ## -- ## --| LOGGERS |-- ## -- ## -- ## -- ##
logger = MiLoggerPersonalizado('CONEXION', 'conexion_bd.log')
log_main = MiLoggerPersonalizado('MAIN', 'main.log')
log_rel = MiLoggerPersonalizado('PG_REL', 'relacional.log')
log_ext = MiLoggerPersonalizado('PG_EXT', 'extensiones.log')
log_cit = MiLoggerPersonalizado('PG_CIT', 'citus.log')
log_col = MiLoggerPersonalizado('PG_COL', 'columnar.log')
log_consultas = MiLoggerPersonalizado('CONSULTAS', 'consultas.log')
log_analisis = MiLoggerPersonalizado('ANALISIS', 'analisis.log')



## -- ## -- ## -- ## --| TEST RAPIDO |-- ## -- ## -- ## -- ##
if __name__ == '__main__':
    import time
    print('1. Conexión directa a PostgreSQL')
    try:
        with psycopg2.connect(
            host=config.DB_HOST,
            port=int(config.DB_PORT),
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