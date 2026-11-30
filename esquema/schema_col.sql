CREATE SCHEMA IF NOT EXISTS citcol;
CREATE EXTENSION IF NOT EXISTS postgis;

--| #--#--# CAMPUS #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Campus (
    id_campus INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    localizacion VARCHAR(150) NOT NULL,
    ubicacion GEOMETRY(Polygon, 4326) NOT NULL
);

--| #--#--# INSTALACION #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Instalacion (
    id_instalacion INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    capacidad INT NOT NULL,
    id_campus INT NOT NULL,
    localizacion VARCHAR(150) NOT NULL,
    superficie DECIMAL(12, 2) NOT NULL,
    ubicacion GEOMETRY(Polygon, 4326) NOT NULL,
    FOREIGN KEY (id_campus) REFERENCES citcol.Campus(id_campus) ON DELETE CASCADE,
    CHECK (capacidad > 0),
    CHECK (superficie > 0)
);

--| #--#--# USUARIO #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Usuario (
    id_usuario INT PRIMARY KEY,
    nombre VARCHAR(25) NOT NULL,
    apellidos VARCHAR(50) NOT NULL,
    correo VARCHAR(100) NOT NULL,
    dir_calle VARCHAR(100) NOT NULL,
    dir_numero VARCHAR(10) NOT NULL,
    dir_piso VARCHAR(10) NOT NULL,
    id_campus INT NOT NULL,
    ubicacion GEOMETRY(Point, 4326) NOT NULL,
    FOREIGN KEY (id_campus) REFERENCES citcol.Campus(id_campus) ON DELETE CASCADE
);

--| #--#--# MONITOR #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Monitor (
    id_usuario INT PRIMARY KEY,
    especialidad VARCHAR(50) NOT NULL,
    titulacion VARCHAR(75) NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES citcol.Usuario(id_usuario) ON DELETE CASCADE
);

--| #--#--# DEPORTISTA #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Deportista (
    id_usuario INT PRIMARY KEY,
    elite BOOLEAN NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES citcol.Usuario(id_usuario) ON DELETE CASCADE
);

--| #--#--# DISCIPLINA #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Disciplina (
    id_disciplina INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    disciplina_padre INT,
    FOREIGN KEY (disciplina_padre) REFERENCES citcol.Disciplina(id_disciplina) ON DELETE SET NULL
);

--| #--#--# ACTIVIDAD (COLUMNAR) #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Actividad (
    id_actividad INT NOT NULL,
    nombre VARCHAR(50) NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    fecha_ini TIMESTAMP NOT NULL,
    fecha_fin TIMESTAMP NOT NULL,
    plazas INT NOT NULL,
    id_instalacion INT NOT NULL,
    id_disciplina INT NOT NULL,
    id_monitor INT NOT NULL,
    CHECK (plazas > 0)
) USING columnar;

--| #--#--# MATERIAL #--#--# |--
CREATE TABLE IF NOT EXISTS citcol.Material (
    id_material INT PRIMARY KEY,
    id_instalacion INT NOT NULL,
    nombre VARCHAR(50) NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    cantidad_total INT NOT NULL,
    cantidad_disponible INT NOT NULL,
    FOREIGN KEY (id_instalacion) REFERENCES citcol.Instalacion(id_instalacion) ON DELETE CASCADE,
    CHECK (cantidad_total >= 0),
    CHECK (cantidad_disponible >= 0),
    CHECK (cantidad_disponible <= cantidad_total)
);

--| Utiliza --> Actividad / Material (COLUMNAR) |--
CREATE TABLE IF NOT EXISTS citcol.Utiliza (
    id_actividad INT NOT NULL,
    id_material INT NOT NULL,
    cantidad_utilizada INT NOT NULL,
    CHECK (cantidad_utilizada > 0)
) USING columnar;

--| Inscripcion --> Actividad / Deportista (COLUMNAR) |--
CREATE TABLE IF NOT EXISTS citcol.Inscripcion (
    id_actividad INT NOT NULL,
    id_deportista INT NOT NULL,
    fecha_inscripcion TIMESTAMP NOT NULL
) USING columnar;

--| #--#--# INDICES ESPACIALES #--#--# |--
CREATE INDEX IF NOT EXISTS idx_campus_ubicacion_geog
ON citcol.Campus
USING GIST ((ubicacion::geography));

CREATE INDEX IF NOT EXISTS idx_instalacion_ubicacion_geog
ON citcol.Instalacion
USING GIST ((ubicacion::geography));

CREATE INDEX IF NOT EXISTS idx_usuario_ubicacion_geog
ON citcol.Usuario
USING GIST ((ubicacion::geography));