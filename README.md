# USC-SportDB

Proyecto de bases de datos para la gestión de instalaciones deportivas de la USC. Implementa y compara varios modelos de almacenamiento sobre los mismos datos deportivos (campus, instalaciones, usuarios, actividades, disciplina, material, inscripciones...).

### Modelos del repositorio

| Modelo | Estado en el flujo principal (`src/main.py`) | Ficheros clave |
|--------|----------------------------------------------|----------------|
| **Relacional** (PostgreSQL + PostGIS) | ✅ Se crea, importa y consulta | `esquema/schema_rel.sql`, `consultas/relacional.sql` |
| **Distribuido** (Citus) | ✅ Se crea, importa y consulta | `esquema/schema_cit.sql`, `esquema/config_cit.sql`, `consultas/distribuido.sql` |
| **Columnar** (Citus Columnar) | ✅ Se crea, importa y consulta | `esquema/schema_col.sql`, `esquema/config_col.sql`, `consultas/columnar.sql` |
| **Grafos** (Neo4j) | ✅ Se importa y consulta | `src/importar_neo4j.py`, `src/neo4j_files/importar.cypher`, `consultas/neo4j.cypher` |
| **Extendido / JSON** | ⚠️ Esquema creado, sin consultas en el flujo principal | `esquema/schema_ext.sql`, `esquema/schema_ext_json.sql`, `consultas/extendido.sql`, `consultas/json.sql` |
| **MongoDB** | ⚠️ Pendiente de integración (sin servicio en Docker ni consultas en `main.py`); sección vacía en `src/consultas.py` | `consultas/mongodb.js` |
| **HBase** | ⚠️ Trabajo independiente en Java | `esquema/schema_hbase.rb`, `src/hbase_files/*.java`

---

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

---

## 🔄 Flujo Principal (`src/main.py`)

El script principal ejecuta las siguientes fases secuencialmente y mide el tiempo de cada una (`iniciardb`, `importar`, `importar_neo4j`, `consultas_sql`, `consultas_neo4j`, `graficas`, `main_total`):

### 1. Inicialización de Bases de Datos
Crea los esquemas en el coordinador Citus:
- **RELACIONAL** (`esquema/schema_rel.sql`)
- **EXTENDIDO** (`esquema/schema_ext.sql`) + **JSON** (`esquema/schema_ext_json.sql`) — solo se crea el esquema
- **DISTRIBUIDO** (`esquema/schema_cit.sql`) - Tablas distribuidas con Citus
- **COLUMNAR** (`esquema/schema_col.sql`) - Tablas columnares con Citus Columnar

### 2. Importación de Datos (PostgreSQL)
- Carga los 10 CSV de `data/relacional/` en orden de dependencias — **`campus` primero** (es la raíz de la que cuelgan instalaciones y usuarios), seguido de `instalacion`, `usuario`, `monitor`, `deportista`, `disciplina`, `actividad`, `material`, `inscripcion`, `utiliza`
- Importa a los modelos **DISTRIBUIDO** y **COLUMNAR** vía `config_cit.sql` / `config_col.sql` (registran los workers y reparten las tablas)

### 3. Importación de Datos (Neo4j)
- `src/importar_neo4j.py` ejecuta dentro del contenedor `docker exec edge-neo4j cypher-shell -f /plugins/importar.cypher`
- `src/neo4j_files/importar.cypher` borra los nodos anteriores, crea restricciones de unicidad y carga los datos desde PostgreSQL vía **APOC + JDBC** (los jars `apoc-5.26.0-*.jar` y `postgresql-42.7.6.jar` se montan en el contenedor desde `src/neo4j_files/` → `/plugins`)

### 4. Ejecución de Consultas SQL
Para cada modelo en `config.ARCHIVOS_SQL` (`relacional.sql`, `distribuido.sql`, `columnar.sql`) ejecuta **dos modalidades** y calcula media/mediana/desviación de los tiempos:
- **Secuencial aleatoria:** cada consulta+parámetros se repite `REPETICIONES` veces en orden barajado (semilla fija `204406`)
- **Concurrente:** `REPETICIONES_CONCURRENTES` tandas con `USUARIOS_SIMULTANEOS` usuarios en los escenarios `misma_consulta`, `consultas_diferentes` y `aleatorio`

Los parámetros de las consultas vienen de **`consultas/param.json`**. Los resultados se guardan en **`consultas/resultados_sql.csv`** (ver formato en *Salidas*).

### 5. Ejecución de Consultas Neo4j
- Carga las consultas de **`consultas/neo4j.cypher`** (cada una marcada con `// -- nombre: <nombre>`)
- Se conecta con el driver `neo4j` a `bolt://localhost:7687` (usuario/clave configurables por entorno: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`; por defecto `neo4j`/`pwalumnobd`)
- Repite el mismo protocolo que en SQL (secuencial aleatorio + concurrente en los 3 escenarios) y **añade sus filas (`modelo=neo4j`) al mismo `resultados_sql.csv`**, conservando las filas SQL anteriores

### 6. Generación de Gráficas
`src/analisis.py` lee el CSV de resultados, **detecta automáticamente los modelos presentes** (incluido `neo4j` si existe) y genera gráficas en `data/graficas/`:
- **Por consulta**: una imagen por consulta ejecutada
- **Globales**: `comparacion_global.png`, `resumen_global.png`

```python
# src/config.py
ARCHIVOS_SQL = ['relacional.sql', 'distribuido.sql', 'columnar.sql']
REPETICIONES = 5                   # Repeticiones secuenciales por consulta+parámetros
USUARIOS_SIMULTANEOS = 5           # Usuarios concurrentes por tanda
REPETICIONES_CONCURRENTES = 30     # Tandas concurrentes por escenario
```

---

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
│   ├── config.py            # Conexión PostgreSQL y parámetros de las consultas
│   ├── postgres.py          # Operaciones BD (pool, init, import CSV, Citus)
│   ├── consultas.py         # Benchmarks SQL + Neo4j (secuencial/concurrente) y exportación CSV
│   ├── importar_neo4j.py    # Importación a Neo4j vía 'docker exec … cypher-shell'
│   ├── analisis.py          # Generación de gráficas desde el CSV (modelos autodetectados)
│   ├── logs.py              # Configuración logging
│   ├── neo4j_files/         # Montado en el contenedor Neo4j como /plugins
│   │   ├── importar.cypher  # Limpieza, constraints y carga desde PostgreSQL (APOC/JDBC)
│   │   ├── apoc-5.26.0-core.jar / apoc-5.26.0-extended.jar
│   │   └── postgresql-42.7.6.jar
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
├── consultas/               # Consultas por modelo + parámetros + resultados
│   ├── relacional.sql / distribuido.sql / columnar.sql   # Baterías SQL (marcador '-- nombre:')
│   ├── extendido.sql / json.sql                          # Preparadas, no ejecutadas por main.py
│   ├── neo4j.cypher         # Consultas Cypher ('// -- nombre:')
│   ├── mongodb.js           # Borrador MongoDB (pendiente de integración)
│   ├── hbase.txt            # Notas/borrador HBase
│   ├── param.json           # Parámetros por consulta SQL
│   └── resultados_sql.csv   # ← SALIDA PRINCIPAL (SQL + Neo4j)
├── data/
│   ├── relacional/          # CSVs origen (10 tablas, campus es la raíz)
│   │   ├── campus.csv       # ¡Imprescindible! Sin él fallan en cascada instalacion/usuario/…
│   │   ├── instalacion.csv, usuario.csv, monitor.csv, deportista.csv
│   │   ├── disciplina.csv, actividad.csv, material.csv
│   │   ├── inscripcion.csv, utiliza.csv
│   │   └── creacion_datos.py  # Generador de los CSV (incluye campus.csv con columna ubicacion)
│   └── graficas/            # ← GRÁFICAS GENERADAS al ejecutar
│       ├── consultas/       # Una .png por consulta del CSV
│       └── global/          # comparacion_global.png, resumen_global.png
├── res_calculados/          # Resultados y datos de referencia (no se regeneran al ejecutar)
│   ├── datos_base/          # resultados_sql.csv + gráficas con el dataset base
│   ├── datos_x5/            # resultados_sql.csv + gráficas con el dataset x5
│   └── csv/datos_base|datos_x5/  # Copia de los 10 CSV de cada dataset
└── img/                     # Diagramas modelo relacional
    ├── modelo_relacional.drawio
    └── modelo_relacional.png
```

---

## 📊 Salidas del Proyecto

### 1. CSV de Tiempos de Consulta
**Ubicación:** `consultas/resultados_sql.csv` (se regenera en cada ejecución; las filas Neo4j se añaden a las SQL)

Columnas por fila:

| Columna | Contenido |
|---------|-----------|
| `modelo` | `relacional` \| `distribuido` \| `columnar` \| `neo4j` |
| `modalidad` | `secuencial` \| `concurrente` |
| `escenario` | `aleatorio` (secuencial) \| `misma_consulta` \| `consultas_diferentes` \| `aleatorio` (concurrente) |
| `usuarios` | Nº de usuarios simultáneos (1 en secuencial) |
| `consulta` | Nombre de la consulta (`RESUMEN_GRUPO` = tiempo total de la tanda concurrente) |
| `parametros` | Parámetros usados (JSON; `{}` en Neo4j) |
| `media_ms`, `mediana_ms`, `desviacion_ms` | Estadísticos de las repeticiones |
| `repeticiones` | Nº de ejecuciones medidas |
| `filas` | Filas devueltas |
| `tiempo_grupo_ms` | Media del tiempo total por tanda (solo en filas `RESUMEN_GRUPO`) |

### 2. Gráficas por Consulta y Globales
**Ubicación:** `data/graficas/consultas/*.png` (una por consulta) y `data/graficas/global/*.png`:

| Archivo | Descripción |
|---------|-------------|
| `comparacion_global.png` | Tiempo medio por modelo (todos los modelos detectados en el CSV, incl. Neo4j) |
| `resumen_global.png` | Tabla resumen global por modelo |
| `<consulta>.png` | Por consulta: media por modelo/modalidad/escenario (p. ej. `actividades_cercanas.png`, `usuarios_campus.png`, `ocupacion_actividades.png`) |

### 3. Logs de Ejecución
Se muestran en consola y registran: inicialización de cada esquema, importación de cada modelo (incl. `[NEO4J]`), consultas ejecutadas/fallidas por escenario, exportación del CSV y gráfica. Al final, `main.py` imprime los tiempos por fase (`iniciardb`, `importar`, `importar_neo4j`, `consultas_sql`, `consultas_neo4j`, `graficas`, `main_total`).

### 4. Resultados de referencia
**Ubicación:** `res_calculados/` — `datos_base/` y `datos_x5/` guardan CSV de tiempos y gráficas ya calculados con dos tamaños de dataset, junto a la copia de los CSV usados en `res_calculados/csv/`. Sirven para comparar sin reejecutar y para restaurar un dataset (ver Notas).

---

## 🐳 Detalles del Cluster Docker

El `docker-compose.yml` define, en la red compartida `practicas-edge` (bridge):

| Servicio | Imagen | Puertos host | Volúmenes | Notas |
|----------|--------|--------------|-----------|-------|
| `coordinador` (`edge-coordinador`) | `build: .` (PostgreSQL + Citus) | `35432:5432` | `./tmp/coordinador` | Depende de los 3 workers sanos (`service_healthy`) |
| `worker1` / `worker2` / `worker3` | `build: .` | — (interno) | `./tmp/worker1..3` | Nodos Citus; healthcheck `pg_isready` |
| `neo4j` (`edge-neo4j`) | `neo4j:5.26.0` (`linux/amd64`) | `7474:7474`, `7687:7687` | `./tmp/neo4j/data`, `./src/neo4j_files:/plugins` | `NEO4J_AUTH=neo4j/pwalumnobd`; los plugins llevan APOC + JDBC de PostgreSQL |

- **Sin conflictos:** PostgreSQL escucha en el 35432 del host y Neo4j en 7474/7687; cada servicio persiste en su propio `./tmp/...`
- **MongoDB y HBase no tienen servicio** en el `docker-compose.yml` actual: sus ficheros (`consultas/mongodb.js`, `src/hbase_files/`, `esquema/schema_hbase.rb`) son trabajo paralelo pendiente de integrar

---

## ⚠️ Notas Importantes

1. **Primera ejecución:** Tarda más al construir imágenes Docker, arrancar Neo4j y crear ambos clusters.
2. **Dataset completo:** Antes de ejecutar, verifica que existen los **10 CSV** en `data/relacional/`, en especial **`campus.csv`** (versión actual con columna `ubicacion` e ids 1-5). El importador salta en silencio cualquier fichero ausente, así que si falta `campus.csv` no verás su error, pero `instalacion`/`usuario` fallarán por FK (`id_campus` no presente) y la cascada tumbará monitor, deportista, actividad, material, inscripcion y utiliza. Si regeneras datos con `data/relacional/creacion_datos.py` (o restauras un dataset desde `res_calculados/csv/datos_base|datos_x5/`), asegúrate de copiar también `campus.csv`.
3. **Puertos:** Si algún puerto está ocupado (35432, 7474, 7687), cámbialo en `docker-compose.yml` y, para PostgreSQL, también `DB_PORT` en `src/config.py`; para Neo4j usa las variables de entorno `NEO4J_URI`/`NEO4J_USER`/`NEO4J_PASSWORD`.
4. **Limpieza:** Los volúmenes persisten entre ejecuciones en `./tmp/` (incl. `./tmp/neo4j`) y el script de inicio hace `docker compose down` **sin** `-v`. Para un reset total: `docker compose down -v` y borra `./tmp/`.
5. **Reproducibilidad:** Las consultas usan semilla fija (`204406`) y parámetros de `consultas/param.json`, por lo que el orden y los casos medidos se repiten entre ejecuciones del mismo dataset.
6. **Resultados precalculados:** `res_calculados/datos_base` y `res_calculados/datos_x5/` permiten comparar tamaños de dataset sin reejecutar los benchmarks.

---

## 📄 Licencia

Ver archivo [LICENSE](LICENSE).
