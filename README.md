# USC-SportDB
Proyecto de bases de datos para la gestión de instalaciones deportivas de la USC. Implementa y compara varios modelos de almacenamiento sobre los mismos datos deportivos (campus, instalaciones, usuarios, actividades, disciplina, material, inscripciones...).


## 📋 Requisitos Previos

- **Docker** y **Docker Compose** instalados (el CLI de Docker debe ser accesible desde Python: la importación a Neo4j usa `docker exec`)
- **Python 3.10+** con pip
- **Git**
- *(Opcional, solo para HBase)* **OpenJDK-17** y un cluster **Apache HBase 2.6.7** instalado en modo Standalone. Es necesario configurar JAVA_HOME y disponer de las bibliotecas de HBase para compilar y ejecutar el código Java de src/hbase_files/.


## Requisitos e ejecución de HBase
Antes de ejecutar `src/main.py`, exportar las rutas de la máquina (Java 17 e HBase 2.6.7):
```bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export HBASE_HOME=/ruta/a/hbase-2.6.7
export HBASE_CP="${HBASE_HOME}/conf:${HBASE_HOME}/lib/*:${HBASE_HOME}/lib/client-facing-thirdparty/*"
```

### Dependencias Python
```bash
pip install -r requirements.txt
```
Principales: `asyncpg`, `psycopg2`, `pandas`, `matplotlib`, `neo4j` (driver usado en `src/consultas.py` para las consultas Cypher)

---

## 🚀 Instalación y Ejecución

### 1. Clonar el repositorio
```bash
git clone https://github.com/CUCURUCHA94/USC-SportDB
cd USC-SportDB
```

### 2. Iniciar el proyecto

#### Linux / macOS / WSL
```bash
chmod +x iniciar.sh
./iniciar.sh
```

#### Windows (PowerShell)
```powershell
.\iniciar.ps1
```

---

## ⚙️ Qué hace el script de inicio

El script `iniciar.sh` / `iniciar.ps1` ejecuta automáticamente el siguiente flujo:

| Paso | Acción | Tiempo aprox. |
|------|--------|---------------|
| 1 | Levanta el cluster Docker: PostgreSQL/Citus (1 coordinador + 3 workers) **y Neo4j** | ~30-60s |
| 2 | Espera 60s a que PostgreSQL y Neo4j estén listos | 60s |
| 3 | Ejecuta `src/main.py` (ver flujo principal abajo) | Variable |
| 4 | Apaga el cluster Docker (`docker compose down`) | ~10s |
| 5 | Muestra tiempo total y ubicación de resultados | - |

> **Puertos expuestos:** `35432` → PostgreSQL (coordinador Citus), `7474` → Neo4j Browser (HTTP), `7687` → Neo4j Bolt. Sin solape entre servicios.


## 📁 Estructura del Proyecto

```
USC-SportDB/
├── iniciar.sh               # Script inicio Linux/macOS
├── iniciar.ps1              # Script inicio Windows
├── docker-compose.yml       # Coordinador + 3 workers Citus + servicio Neo4j
├── Dockerfile               # Imagen PostgreSQL + Citus (coordinador/workers)
├── requirements.txt         # Dependencias Python (asyncpg, neo4j driver, pandas...)
├── pg_hba.conf              # Configuración acceso PostgreSQL
├── entrypoint.sh            # Entry point Docker
├── src/
│   ├── main.py              # Orquestador principal (init → import PG → import Neo4j → consultas → gráficas)
│   ├── config.py            # Parámetros de conexión y consultas
│   ├── postgres.py          # Operaciones BD (pool, init, import CSV, Citus)
│   ├── consultas.py         # Benchmarks SQL + Neo4j (secuencial/concurrente) y exportación CSV
│   ├── importar_neo4j.py    # Importación a Neo4j vía 'docker exec … cypher-shell'
│   ├── consultas_mongodb.py # Soporte MongoDB
│   ├── analisis.py          # Generación de gráficas desde el CSV (modelos autodetectados)
│   ├── logs.py              # Configuración logging
│   ├── neo4j_files/         # Montado en el contenedor Neo4j como /plugins
│   │   ├── importar.cypher  # Limpieza, constraints y carga desde PostgreSQL (APOC/JDBC)
│   │   ├── apoc-5.26.0-core.jar / apoc-5.26.0-extended.jar
│   │   └── postgresql-42.7.6.jar
│   ├── mongodb_files/       # Scripts setup/índices/sharding 
│   │   ├── init-mongo.sh / setup.js / indices.js / sharding.js
│   └── hbase_files/         # (Independiente) Cliente Java HBase: Main/Importar/Consultas/ConexionHBase.java (+ .class)
├── esquema/                 # Esquemas / DDL
│   ├── schema_rel.sql       # Relacional (con PostGIS)
│   ├── schema_ext.sql       # Extendido
│   ├── schema_ext_json.sql  # JSON (extensión del extendido)
│   ├── schema_cit.sql       # Distribuido (Citus)
│   ├── schema_col.sql       # Columnar (Citus Columnar)
│   ├── config_cit.sql       # Registro de workers y distribución (modelo distribuido)
│   ├── config_col.sql       # Registro de workers y distribución (modelo columnar)
│   └── schema_hbase.rb      # (Independiente) Creación de tablas HBase (script Ruby de shell)
├── consultas/               # Consultas por modelo + parámetros
│   ├── relacional.sql / distribuido.sql / columnar.sql   # Baterías SQL (marcador '-- nombre:')
│   ├── extendido.sql / json.sql                          # Preparadas, no ejecutadas por main.py
│   ├── neo4j.cypher         # Consultas Cypher ('// -- nombre:')
│   ├── mongodb.js           # Borrador MongoDB (pendiente de integración)
│   ├── hbase.txt            # Notas/borrador HBase
│   └── param.json           # Parámetros por consulta SQL
├── data/
│   ├── relacional/          # CSVs origen (10 tablas, campus es la raíz)
│   │   ├── campus.csv       # ¡Imprescindible! Sin él fallan en cascada instalacion/usuario/…
│   │   ├── instalacion.csv, usuario.csv, monitor.csv, deportista.csv
│   │   ├── disciplina.csv, actividad.csv, material.csv
│   │   ├── inscripcion.csv, utiliza.csv
│   │   └── creacion_datos.py  # Generador de los CSV (incluye campus.csv con columna ubicacion)
│   ├── mongodb/             # Documentos JSON de ejemplo para MongoDB
│   │   ├── usuarios.json
│   │   ├── instalaciones.json
│   │   └── actividades.json
│   └── graficas/            # ← GRÁFICAS GENERADAS al ejecutar
│       ├── consultas/       # Una .png por consulta del CSV
│       └── global/          # comparacion_global.png, resumen_global.png
├── precalculados/           # Resultados y gráficas de referencia (no se regeneran al ejecutar)
│   ├── neo4j/               # resultados_sql.csv + consultas/ y global/
│   ├── distribuido/         # datos_base/ y datos_x5/ con resultados_sql.csv + consultas/ y global/
│   │   └── csv/             # CSV de datasets base y x5 usados
│   ├── extendido/           # resultados_sql.csv + consultas/ y global/
│   ├── hbase/               # consultas/ y global/
│   └── datos_csv/           # x1 y x5 con los 10 CSV de cada dataset
└── img/                     # Diagramas y capturas
    ├── modelo_relacional.drawio
    ├── modelo_relacional.png
    └── neo4j.png            # Captura del modelo de grafos
```

## ⚠️ Notas Importantes

1. **Primera ejecución:** Tarda más al construir imágenes Docker, arrancar Neo4j y crear ambos clusters.
2. **Dataset completo:** Antes de ejecutar, verifica que existen los **10 CSV** en `data/relacional/`, en especial **`campus.csv`** (versión actual con columna `ubicacion` e ids 1-5). El importador salta en silencio cualquier fichero ausente, así que si falta `campus.csv` no verás su error, pero `instalacion`/`usuario` fallarán por FK (`id_campus` no presente) y la cascada tumbará monitor, deportista, actividad, material, inscripcion y utiliza. Si regeneras datos con `data/relacional/creacion_datos.py` (o restauras un dataset desde `res_calculados/csv/datos_base|datos_x5/`), asegúrate de copiar también `campus.csv`.
3. **Puertos:** Si algún puerto está ocupado (35432, 7474, 7687), cámbialo en `docker-compose.yml` y, para PostgreSQL, también `DB_PORT` en `src/config.py`; para Neo4j usa las variables de entorno `NEO4J_URI`/`NEO4J_USER`/`NEO4J_PASSWORD`.
4. **Limpieza:** Los volúmenes persisten entre ejecuciones en `./tmp/` (incl. `./tmp/neo4j`) y el script de inicio hace `docker compose down` **sin** `-v`. Para un reset total: `docker compose down -v` y borra `./tmp/`.
5. **Reproducibilidad:** Las consultas usan semilla fija (`204406`) y parámetros de `consultas/param.json`, por lo que el orden y los casos medidos se repiten entre ejecuciones del mismo dataset.
6. **Resultados precalculados:** `res_calculados/datos_base` y `res_calculados/datos_x5/` permiten comparar tamaños de dataset sin reejecutar los benchmarks.