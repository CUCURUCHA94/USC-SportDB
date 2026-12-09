# USC-SportDB

Proyecto de bases de datos para la gestión de instalaciones deportivas de la USC. Implementa y compara 6 modelos de almacenamiento diferentes: **Relacional**, **Extendido (JSON)**, **Distribuido (Citus)**, **Columnar (Citus Columnar y HBase)**, **Grafos (Neo4j)**.

---

## 📋 Requisitos Previos

- **Docker** y **Docker Compose** instalados
- **Python 3.10+** con pip
- **Git**

### Dependencias Python
```bash
pip install -r requirements.txt
```
Principales: `asyncpg`, `psycopg2`, `pandas`, `matplotlib`, `neo4j`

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
| 1 | Levanta el cluster Docker (1 coordinador + 3 workers Citus) | ~30-60s |
| 2 | Espera 60s a que PostgreSQL esté listo | 60s |
| 3 | Ejecuta `src/main.py` (ver flujo principal abajo) | Variable |
| 4 | Apaga el cluster Docker | ~10s |
| 5 | Muestra tiempo total y ubicación de resultados | - |

> **Nota:** El puerto expuesto es **35432** (mapeado al 5432 interno del coordinador).

---

## 🔄 Flujo Principal (`src/main.py`)

El script principal ejecuta las siguientes fases secuencialmente:

### 1. Inicialización de Bases de Datos
Crea los esquemas en el coordinador Citus:
- **RELACIONAL** (`esquema/schema_rel.sql`)
- **EXTENDIDO** (`esquema/schema_ext.sql`) + **JSON** (`esquema/schema_ext_json.sql`)
- **DISTRIBUIDO** (`esquema/schema_cit.sql`) - Tablas distribuidas con Citus
- **COLUMNAR** (`esquema/schema_col.sql`) - Tablas columnares con Citus Columnar

### 2. Importación de Datos
- Carga CSV desde `data/relacional/` en orden de dependencias (10 tablas)
- Importa datos a modelos **DISTRIBUIDO** y **COLUMNAR** vía `config_cit.sql` / `config_col.sql`

### 3. Ejecución de Consultas SQL
Ejecuta baterías de consultas definidas en:
- `consultas/relacional.sql`
- `consultas/distribuido.sql`
- `consultas/columnar.sql`

Configuración en `src/config.py`:
```python
REPETICIONES = 5           # Veces que se repite cada consulta
USUARIOS_SIMULTANEOS = 5   # Concurrencia
REPETICIONES_CONCURRENTES = 30
```

Los tiempos de ejecución se guardan en **`consultas/resultados_sql.csv`**

### 4. Generación de Gráficas
Lee el CSV de resultados y genera gráficas en `data/graficas/`:
- **Por consulta** (7 gráficas): actividades_cercanas, actividades_descripcion, disciplina_ascendente, disciplina_descendiente, instalaciones_material, material_descripcion, ocupacion_actividades, usuarios_campus
- **Globales** (2 gráficas): comparacion_global.png, resumen_global.png

---

## 📁 Estructura del Proyecto

```
USC-SportDB/
├── iniciar.sh              # Script inicio Linux/macOS
├── iniciar.ps1             # Script inicio Windows
├── docker-compose.yml      # Cluster Citus (1 coord + 3 workers)
├── Dockerfile              # Imagen PostgreSQL + Citus
├── requirements.txt        # Dependencias Python
├── pg_hba.conf             # Configuración acceso PostgreSQL
├── entrypoint.sh           # Entry point Docker
├── src/
│   ├── main.py             # Orquestador principal
│   ├── config.py           # Parámetros de conexión y consultas
│   ├── postgres.py         # Operaciones BD (pool, init, import, Citus)
│   ├── consultas.py        # Ejecución consultas SQL + medición tiempos
│   ├── analisis.py         # Generación de gráficas desde CSV
│   └── logs.py             # Configuración logging
├── esquema/                # Esquemas SQL (DDL)
│   ├── schema_rel.sql
│   ├── schema_ext.sql
│   ├── schema_ext_json.sql
│   ├── schema_cit.sql
│   └── schema_col.sql
├── consultas/              # Consultas SQL + resultados
│   ├── relacional.sql
│   ├── distribuido.sql
│   ├── columnar.sql
│   ├── extendido.sql
│   ├── json.sql
│   ├── neo4j.cypher
│   ├── mongodb.js
│   ├── hbase.txt
│   ├── param.json
│   └── resultados_sql.csv  # ← SALIDA PRINCIPAL
├── data/
│   ├── relacional/         # CSVs origen (10 tablas)
│   │   ├── campus.csv
│   │   ├── instalacion.csv
│   │   ├── usuario.csv
│   │   ├── monitor.csv
│   │   ├── deportista.csv
│   │   ├── disciplina.csv
│   │   ├── actividad.csv
│   │   ├── material.csv
│   │   ├── inscripcion.csv
│   │   └── utiliza.csv
│   └── graficas/           # ← GRÁFICAS GENERADAS
│       ├── consultas/      # 8 gráficas por consulta
│       └── global/         # 2 gráficas globales
├── res_calculados/         # Resultados precalculados (referencia)
│   ├── datos_base/
│   └── datos_x5/
└── img/                    # Diagramas modelo relacional
    ├── modelo_relacional.drawio
    └── modelo_relacional.png
```

---

## 📊 Salidas del Proyecto

### 1. CSV de Tiempos de Consulta
**Ubicación:** `consultas/resultados_sql.csv`

Contiene mediciones de tiempo (ms) para cada consulta en cada modelo:
- Modelo: `relacional`, `distribuido`, `columnar`
- Consulta: nombre de la consulta
- Repetición: 1..5
- Tiempo: milisegundos
- Concurrent: true/false

### 2. Gráficas por Consulta
**Ubicación:** `data/graficas/consultas/*.png`

| Archivo | Descripción |
|---------|-------------|
| `actividades_cercanas.png` | Comparativa modelos en consulta geoespacial |
| `actividades_descripcion.png` | Búsqueda por descripción actividad |
| `disciplina_ascendente.png` | Ordenación ascendente disciplinas |
| `disciplina_descendiente.png` | Ordenación descendente disciplinas |
| `instalaciones_material.png` | Join instalaciones-material |
| `material_descripcion.png` | Búsqueda material por descripción |
| `ocupacion_actividades.png` | Ocupación de actividades |
| `usuarios_campus.png` | Usuarios por campus |

### 3. Gráficas Globales
**Ubicación:** `data/graficas/global/*.png`

| Archivo | Descripción |
|---------|-------------|
| `comparacion_global.png` | Comparativa agregada todos los modelos |
| `resumen_global.png` | Resumen estadístico global |

### 4. Logs de Ejecución
Se muestran en consola y registran:
- Inicialización de cada esquema
- Importación de cada modelo
- Tiempos de cada fase (`iniciardb`, `importar`, `consultas_sql`, `graficas`, `main_total`)

---

## 🐳 Detalles del Cluster Docker

El `docker-compose.yml` define:
- **Coordinador** (`edge-coordinador`): Puerto 35432 expuesto, depende de 3 workers sanos
- **Workers** (`edge-worker1/2/3`): Nodos Citus para almacenamiento distribuido/columnar
- **Red:** `practicas-edge` (bridge)
- **Volúmenes:** Persistencia en `./tmp/{coordinador,worker1,worker2,worker3}`

---

## ⚠️ Notas Importantes

1. **Primera ejecución:** Tarda más al construir imágenes Docker y crear esquemas
2. **Puertos:** Si el 35432 está ocupado, cambia `DB_PORT` en `src/config.py` y el mapeo en `docker-compose.yml`
3. **Limpieza:** Los volúmenes en `./tmp/` persisten entre ejecuciones. Para reset total: `docker compose down -v && rm -rf tmp/`
4. **Resultados precalculados:** La carpeta `res_calculados/` contiene resultados de referencia para `datos_base` y `datos_x5`

---

## 📄 Licencia

Ver archivo [LICENSE](LICENSE).