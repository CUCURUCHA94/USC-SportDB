## -- ## -- ## -- ## --| CONSULTAS |-- ## -- ## -- ## -- ##
ARCHIVOS_SQL = ['relacional.sql', 'json.sql', 'extendido.sql']#, 'distribuido.sql', 'columnar.sql' ] 
REPETICIONES = 5
USUARIOS_SIMULTANEOS = 5
REPETICIONES_CONCURRENTES = 30

## -- ## -- ## -- ## --| POSTGREE |-- ## -- ## -- ## -- ##
DB_HOST = '127.0.0.1' #Forzamos IPv4
DB_PORT = '35432' #'25432' -> Con la normal, '35432' -> Con distribuido/iniciar.sh
DB_NAME ='edge' #'postgres' #'edge'
DB_USER ='alumnobd' #'postgres' #'alumnobd'
DB_PASSWORD ='pwalumnobd'#' '  #'pwalumnobd'


## -- ## -- ## -- ## --| NEO4J |-- ## -- ## -- ## -- ##
NEO4J_URI = 'bolt://localhost:7687'
NEO4J_USER = 'neo4j'
NEO4J_PASSWORD = 'pwalumnobd'
NEO4J_DATABASE = 'neo4j'
NEO4J_CONTAINER = 'edge-neo4j'
NEO4J_IMPORT = '/plugins/importar.cypher'
NEO4J_CONSULTAS = 'neo4j.cypher'

## -- ## -- ## -- ## --| MONGODB |-- ## -- ## -- ## -- ##
MONGO_URI = 'mongodb://127.0.0.1:27117'
MONGO_DATABASE = 'sportdb'
MONGO_SERVER_SELECTION_TIMEOUT_MS = 5000

## -- ## -- ## -- ## --| HBASE |-- ## -- ## -- ## -- ##
#HBASE_HOME = '/home/candela/Descargas/hbase-2.6.7'
#HBASE_JAVA_HOME = '/usr/lib/jvm/java-17-openjdk-amd64'
#HBASE_CLASES = 'src/hbase_files'
#HBASE_MAIN = 'MainHBase'
CONSULTAS_HBASE = [ 'ocupacion_actividades', 'instalaciones_material', 'disciplina_descendiente', 'disciplina_ascendente', 'actividades_descripcion',
                    'material_descripcion', 'usuarios_campus', 'actividades_cercanas', ]


import os
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # raíz do repo se config.py está en src/

# 1. Java: prioriza HBASE_JAVA_HOME, despois JAVA_HOME, e por último o 'java' do PATH
_java_env = os.environ.get("HBASE_JAVA_HOME") or os.environ.get("JAVA_HOME")
if _java_env:
    HBASE_JAVA_HOME = _java_env
    HBASE_JAVA_BIN = str(Path(HBASE_JAVA_HOME) / "bin" / "java")
else:
    _java_en_path = shutil.which("java")
    HBASE_JAVA_BIN = _java_en_path or "java"
    HBASE_JAVA_HOME = str(Path(HBASE_JAVA_BIN).resolve().parent.parent) if _java_en_path else ""

# 2. HBase: configurable por contorno, cun fallback xenérico
HBASE_HOME = os.environ.get("HBASE_HOME", "/opt/hbase")
HBASE_CP = os.environ.get("HBASE_CP", "")

# 3. Clases compiladas: ruta relativa ao repo (sen usuario)
HBASE_CLASES = os.environ.get("HBASE_CLASES", str(BASE_DIR / "src" / "hbase_files"))
HBASE_MAIN = "MainHBase"
