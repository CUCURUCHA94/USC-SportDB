--actividad	20000 (sus datos, id instalacion, id disciplina e id monitor) --> instalacion, disciplina y monitor
--campus	5 (sus datos)
--deportista	8000 (id usuario y sus datos) --> usuario
--disciplina	24 (sus datos)
--inscripcion	649706 (id actividad, id deportista y sus datos) --> actividad y deportista
--instalacion	50 (sus datos e id campus) --> campus
--material	2000 (id instalacion y sus datos) --> instalacion
--monitor	2000 (id usuario y sus datos) --> usuario
--usuario	10000 (tiene datos de usuario e id campus) --> campus
--utiliza	40108 (id actividad, id material y sus datos) --> actividad y material

CREATE SCHEMA IF NOT EXISTS extendido;
DROP SCHEMA extendido CASCADE;
CREATE SCHEMA extendido;

CREATE TYPE extendido.t_campus AS (
    id_campus integer,
    nombre varchar,
    localizacion varchar,
    ubicacion geometry(Polygon, 4326)
);

CREATE TYPE extendido.t_usuario AS (
    id_usuario integer,
    nombre varchar,
    apellidos varchar,
    correo varchar,
    dir_calle varchar,
    dir_numero varchar,
    dir_piso varchar,
    id_campus integer,
    ubicacion geometry(Point, 4326)
);

CREATE TYPE extendido.t_deportista AS (
    id_usuario integer,
    elite boolean
);

CREATE TYPE extendido.t_monitor AS (
    id_usuario integer,
    especialidad varchar,
    titulacion varchar
);

CREATE TYPE extendido.t_disciplina AS (
    id_disciplina integer,
    nombre varchar,
    descripcion varchar,
    disciplina_padre integer
);

CREATE TYPE extendido.t_instalacion AS (
    id_instalacion integer,
    nombre varchar,
    capacidad integer,
    id_campus integer,
    localizacion varchar,
    superficie numeric,
    ubicacion geometry(Polygon, 4326)
);

CREATE TYPE extendido.t_actividad AS (
    id_actividad integer,
    nombre varchar,
    descripcion varchar,
    fecha_ini timestamp,
    fecha_fin timestamp,
    plazas integer,
    id_instalacion integer,
    id_disciplina integer,
    id_monitor integer
);

CREATE TYPE extendido.t_material AS (
    id_material integer,
    id_instalacion integer,
    nombre varchar,
    descripcion varchar,
    cantidad_total integer,
    cantidad_disponible integer
);

CREATE TYPE extendido.t_utiliza AS (
    id_actividad integer,
    id_material integer,
    cantidad_utilizada integer
);

CREATE TYPE extendido.t_inscripcion AS (
    id_actividad integer,
    id_deportista integer,
    fecha_inscripcion timestamp
);

CREATE TABLE extendido.actividad_agregado (
    id_actividad integer PRIMARY KEY,
    actividad extendido.t_actividad,
    monitor extendido.t_monitor,
    instalacion extendido.t_instalacion,
    disciplina extendido.t_disciplina,
    campus extendido.t_campus
);

CREATE TABLE extendido.utiliza_agregado (
    id_registro bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    utiliza extendido.t_utiliza,
    material extendido.t_material,
    instalacion extendido.t_instalacion
);

CREATE TABLE extendido.inscripcion_agregado (
    id_registro bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inscripcion extendido.t_inscripcion,
    actividad extendido.t_actividad
);

CREATE TABLE extendido.usuario (
    id_usuario integer PRIMARY KEY,
    usuario extendido.t_usuario
);

CREATE TABLE extendido.deportista (
    id_usuario integer PRIMARY KEY,
    deportista extendido.t_deportista
);

INSERT INTO extendido.actividad_agregado (
    id_actividad,
    actividad,
    instalacion,
    campus,
    disciplina,
    monitor
)
SELECT
    a.id_actividad,
    ROW(a.id_actividad, a.nombre, a.descripcion, a.fecha_ini,
        a.fecha_fin, a.plazas, a.id_instalacion,
        a.id_disciplina, a.id_monitor)::extendido.t_actividad,
    ROW(i.id_instalacion, i.nombre, i.capacidad, i.id_campus,
        i.localizacion, i.superficie, i.ubicacion)::extendido.t_instalacion,
    ROW(c.id_campus, c.nombre, c.localizacion, c.ubicacion)::extendido.t_campus,
    ROW(d.id_disciplina, d.nombre, d.descripcion,
        d.disciplina_padre)::extendido.t_disciplina,
    ROW(m.id_usuario, m.especialidad, m.titulacion)::extendido.t_monitor
FROM relacional.actividad a
JOIN relacional.instalacion i ON i.id_instalacion = a.id_instalacion
JOIN relacional.campus c ON c.id_campus = i.id_campus
JOIN relacional.disciplina d ON d.id_disciplina = a.id_disciplina
JOIN relacional.monitor m ON m.id_usuario = a.id_monitor;

INSERT INTO extendido.utiliza_agregado (
    utiliza, material, instalacion
)
SELECT
    ROW(u.id_actividad, u.id_material, u.cantidad_utilizada)::extendido.t_utiliza,
    ROW(mat.id_material, mat.id_instalacion, mat.nombre,
        mat.descripcion, mat.cantidad_total,
        mat.cantidad_disponible)::extendido.t_material,
    ROW(i.id_instalacion, i.nombre, i.capacidad, i.id_campus,
        i.localizacion, i.superficie, i.ubicacion)::extendido.t_instalacion
FROM relacional.utiliza u
JOIN relacional.material mat ON mat.id_material = u.id_material
JOIN relacional.instalacion i ON i.id_instalacion = mat.id_instalacion;

INSERT INTO extendido.inscripcion_agregado (
    inscripcion, actividad
)
SELECT
    ROW(i.id_actividad, i.id_deportista,
        i.fecha_inscripcion)::extendido.t_inscripcion,
    ROW(a.id_actividad, a.nombre, a.descripcion, a.fecha_ini,
        a.fecha_fin, a.plazas, a.id_instalacion,
        a.id_disciplina, a.id_monitor)::extendido.t_actividad
FROM relacional.inscripcion i
JOIN relacional.actividad a ON a.id_actividad = i.id_actividad;

INSERT INTO extendido.usuario
SELECT
    u.id_usuario,
    ROW(u.id_usuario, u.nombre, u.apellidos, u.correo,
        u.dir_calle, u.dir_numero, u.dir_piso,
        u.id_campus, u.ubicacion)::extendido.t_usuario
FROM relacional.usuario u;

INSERT INTO extendido.deportista
SELECT
    d.id_usuario,
    ROW(d.id_usuario, d.elite)::extendido.t_deportista
FROM relacional.deportista d;

-- Índices espaciales para acelerar consultas geográficas
CREATE INDEX IF NOT EXISTS idx_ext_usuario_ubicacion_geog
ON extendido.usuario
USING GIST ((((usuario).ubicacion)::geography));

CREATE INDEX IF NOT EXISTS idx_ext_act_instalacion_ubicacion_geog
ON extendido.actividad_agregado
USING GIST ((((instalacion).ubicacion)::geography));

CREATE INDEX IF NOT EXISTS idx_ext_act_campus_ubicacion_geog
ON extendido.actividad_agregado
USING GIST ((((campus).ubicacion)::geography));

SELECT 'actividad_agregado', COUNT(*) FROM extendido.actividad_agregado
UNION ALL
SELECT 'utiliza_agregado', COUNT(*) FROM extendido.utiliza_agregado
UNION ALL
SELECT 'inscripcion_agregado', COUNT(*) FROM extendido.inscripcion_agregado
UNION ALL
SELECT 'usuario', COUNT(*) FROM extendido.usuario
UNION ALL
SELECT 'deportista', COUNT(*) FROM extendido.deportista;