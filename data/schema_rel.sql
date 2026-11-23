
CREATE SCHEMA IF NOT EXISTS relacional;
CREATE EXTENSION IF NOT EXISTS postgis;

--| #--#--# CAMPUS #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Campus (
    id_campus INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    localizacion VARCHAR(150) NOT NULL,
    ubicacion GEOMETRY(Polygon, 4326) NOT NULL
);

--| #--#--# INSTALACION #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Instalacion (
    id_instalacion INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    capacidad INT NOT NULL,
    id_campus INT NOT NULL,
    localizacion VARCHAR(150) NOT NULL,
    superficie DECIMAL(12, 2) NOT NULL,
    ubicacion GEOMETRY(Polygon, 4326) NOT NULL,
    FOREIGN KEY (id_campus) REFERENCES relacional.Campus(id_campus) ON DELETE CASCADE,
    CHECK (capacidad > 0),
    CHECK (superficie > 0)
);

--| #--#--# USUARIO #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Usuario (
    id_usuario INT PRIMARY KEY,
    nombre VARCHAR(25) NOT NULL,
    apellidos VARCHAR(50) NOT NULL,
    correo VARCHAR(100) NOT NULL,
    dir_calle VARCHAR(100) NOT NULL,
    dir_numero VARCHAR(10) NOT NULL,
    dir_piso VARCHAR(10) NOT NULL,
    id_campus INT NOT NULL,
    ubicacion GEOMETRY(Point, 4326) NOT NULL,
    FOREIGN KEY (id_campus) REFERENCES relacional.Campus(id_campus) ON DELETE CASCADE
);

--| #--#--# MONITOR #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Monitor (
    id_usuario INT PRIMARY KEY,
    especialidad VARCHAR(50) NOT NULL,
    titulacion VARCHAR(75) NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES relacional.Usuario(id_usuario) ON DELETE CASCADE
);

--| #--#--# DEPORTISTA #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Deportista (
    id_usuario INT PRIMARY KEY,
    elite BOOLEAN NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES relacional.Usuario(id_usuario) ON DELETE CASCADE
);

--| #--#--# DISCIPLINA #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Disciplina (
    id_disciplina INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    disciplina_padre INT, --Permitimos para un base
    FOREIGN KEY (disciplina_padre) REFERENCES relacional.Disciplina(id_disciplina) ON DELETE SET NULL
);

--| #--#--# ACTIVIDAD #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Actividad (
    id_actividad INT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    fecha_ini TIMESTAMP NOT NULL,
    fecha_fin TIMESTAMP NOT NULL,
    plazas INT NOT NULL,
    id_instalacion INT NOT NULL,
    id_disciplina INT NOT NULL,
    id_monitor INT NOT NULL,
    FOREIGN KEY (id_instalacion) REFERENCES relacional.Instalacion(id_instalacion) ON DELETE CASCADE,
    FOREIGN KEY (id_disciplina) REFERENCES relacional.Disciplina(id_disciplina) ON DELETE CASCADE,
    FOREIGN KEY (id_monitor) REFERENCES relacional.Monitor(id_usuario) ON DELETE CASCADE,
    CHECK (plazas > 0)
);

--| #--#--# MATERIAL #--#--# |--
CREATE TABLE IF NOT EXISTS relacional.Material (
    id_material INT PRIMARY KEY,
    id_instalacion INT NOT NULL,
    nombre VARCHAR(50) NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    cantidad_total INT NOT NULL,
    cantidad_disponible INT NOT NULL,
    FOREIGN KEY (id_instalacion) REFERENCES relacional.Instalacion(id_instalacion) ON DELETE CASCADE,
    CHECK (cantidad_total >= 0),
    CHECK (cantidad_disponible >= 0),
    CHECK (cantidad_disponible <= cantidad_total)
);

--| Utiliza --> Actividad / Material
CREATE TABLE IF NOT EXISTS relacional.Utiliza (
    id_actividad INT NOT NULL,
    id_material INT NOT NULL,
    cantidad_utilizada INT NOT NULL,
    PRIMARY KEY (id_actividad, id_material),
    FOREIGN KEY (id_actividad) REFERENCES relacional.Actividad(id_actividad) ON DELETE CASCADE,
    FOREIGN KEY (id_material) REFERENCES relacional.Material(id_material) ON DELETE CASCADE,
    CHECK (cantidad_utilizada > 0)
);

--| Inscripcion --> Actividad / Deportista
CREATE TABLE IF NOT EXISTS relacional.Inscripcion (
    id_actividad INT NOT NULL,
    id_deportista INT NOT NULL,
    fecha_inscripcion TIMESTAMP NOT NULL,
    PRIMARY KEY (id_actividad, id_deportista),
    FOREIGN KEY (id_actividad) REFERENCES relacional.Actividad(id_actividad) ON DELETE CASCADE,
    FOREIGN KEY (id_deportista) REFERENCES relacional.Deportista(id_usuario) ON DELETE CASCADE
);


--| #--#--# CALCULO AUTOMATICO DE SUPERFICIE #--#--# |--

CREATE OR REPLACE FUNCTION relacional.calcular_superficie()
RETURNS TRIGGER AS $$
BEGIN
    NEW.superficie := ST_Area(NEW.ubicacion::geography);
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_calcular_superficie
ON relacional.Instalacion;

CREATE TRIGGER trg_calcular_superficie
BEFORE INSERT OR UPDATE OF ubicacion, superficie
ON relacional.Instalacion
FOR EACH ROW
EXECUTE FUNCTION relacional.calcular_superficie();


--| #--#--# INDICES ESPACIALES #--#--# |--
CREATE INDEX IF NOT EXISTS idx_campus_ubicacion_geog
ON relacional.Campus
USING GIST ((ubicacion::geography));

CREATE INDEX IF NOT EXISTS idx_instalacion_ubicacion_geog
ON relacional.Instalacion
USING GIST ((ubicacion::geography));

CREATE INDEX IF NOT EXISTS idx_usuario_ubicacion_geog
ON relacional.Usuario
USING GIST ((ubicacion::geography));
