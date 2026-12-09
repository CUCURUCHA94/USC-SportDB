## -- ## -- ## -- ## --| CONSULTAS |-- ## -- ## -- ## -- ##
ARCHIVOS_SQL = ['relacional.sql', 'distribuido.sql', 'columnar.sql' ] #
REPETICIONES = 5
USUARIOS_SIMULTANEOS = 5
REPETICIONES_CONCURRENTES = 30

## -- ## -- ## -- ## --| POSTGREE |-- ## -- ## -- ## -- ##
DB_HOST = '127.0.0.1' #Forzamos IPv4
DB_PORT = '35432' #'25432' -> Con la normal, '35432' -> Con distribuido/iniciar.sh
DB_NAME ='edge' #'postgres' #'edge'
DB_USER ='alumnobd' #'postgres' #'alumnobd'
DB_PASSWORD ='pwalumnobd'#' '  #'pwalumnobd'
