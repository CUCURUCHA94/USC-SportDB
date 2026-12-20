-- actividad_agregado = campus (5) + disciplina (24) + instalación (50) + monitor (2000) + actividad (20000)
-- utiliza_agregado = instalación (50) + material (2000) + utiliza (40108)
-- inscripción_agregado = actividad + inscripción (649706)
-- usuario
-- deportista

DROP SCHEMA IF EXISTS exjson CASCADE;
CREATE SCHEMA exjson;

CREATE TABLE exjson.actividad_agregado (
    id_actividad INTEGER PRIMARY KEY,
    actividad JSONB,
    monitor JSONB,
    instalacion JSONB,
    disciplina JSONB,
    campus JSONB
);

CREATE TABLE exjson.utiliza_agregado (
    id_instalacion INTEGER PRIMARY KEY,
    instalacion JSONB,
    materiales JSONB
);

CREATE TABLE exjson.inscripcion_agregado (
    id_actividad INTEGER PRIMARY KEY,
    actividad JSONB,
    inscripciones JSONB
);

CREATE TABLE exjson.usuario (
    id_usuario INTEGER PRIMARY KEY,
    usuario JSONB
);

CREATE TABLE exjson.deportista (
    id_usuario INTEGER PRIMARY KEY,
    deportista JSONB
);

INSERT INTO exjson.actividad_agregado
SELECT
    a.id_actividad,
    jsonb_build_object(
        'id_actividad', a.id_actividad,
        'nombre', a.nombre,
        'descripcion', a.descripcion,
        'fecha_ini', a.fecha_ini,
        'fecha_fin', a.fecha_fin,
        'plazas', a.plazas
    ),
    jsonb_build_object(
        'id_usuario', m.id_usuario,
        'especialidad', m.especialidad,
        'titulacion', m.titulacion
    ),
    jsonb_build_object(
        'id_instalacion', i.id_instalacion,
        'nombre', i.nombre,
        'capacidad', i.capacidad,
        'id_campus', i.id_campus,
        'localizacion', i.localizacion,
        'superficie', i.superficie,
        'ubicacion', ST_AsGeoJSON(i.ubicacion)::jsonb
    ),
    jsonb_build_object(
        'id_disciplina', d.id_disciplina,
        'nombre', d.nombre,
        'descripcion', d.descripcion,
        'disciplina_padre', d.disciplina_padre
    ),
    jsonb_build_object(
        'id_campus', c.id_campus,
        'nombre', c.nombre,
        'localizacion', c.localizacion,
        'ubicacion', ST_AsGeoJSON(c.ubicacion)::jsonb
    )
FROM relacional.actividad a
JOIN relacional.instalacion i
    ON i.id_instalacion = a.id_instalacion
JOIN relacional.campus c
    ON c.id_campus = i.id_campus
JOIN relacional.disciplina d
    ON d.id_disciplina = a.id_disciplina
JOIN relacional.monitor m
    ON m.id_usuario = a.id_monitor;

INSERT INTO exjson.utiliza_agregado
SELECT
    i.id_instalacion,
    jsonb_build_object(
        'id_instalacion', i.id_instalacion,
        'nombre', i.nombre,
        'capacidad', i.capacidad,
        'id_campus', i.id_campus,
        'localizacion', i.localizacion,
        'superficie', i.superficie,
        'ubicacion', ST_AsGeoJSON(i.ubicacion)::jsonb
    ),
    COALESCE(
        (
            SELECT jsonb_agg(
                jsonb_build_object(
                    'id_material', mat.id_material,
                    'nombre', mat.nombre,
                    'descripcion', mat.descripcion,
                    'cantidad_total', mat.cantidad_total,
                    'cantidad_disponible', mat.cantidad_disponible,
                    'utilizaciones', COALESCE(
                        (
                            SELECT jsonb_agg(
                                jsonb_build_object(
                                    'id_actividad', u.id_actividad,
                                    'cantidad_utilizada', u.cantidad_utilizada
                                )
                            )
                            FROM relacional.utiliza u
                            WHERE u.id_material = mat.id_material
                        ),
                        '[]'::jsonb
                    )
                )
            )
            FROM relacional.material mat
            WHERE mat.id_instalacion = i.id_instalacion
        ),
        '[]'::jsonb
    )
FROM relacional.instalacion i;

INSERT INTO exjson.inscripcion_agregado
SELECT
    a.id_actividad,
    jsonb_build_object(
        'id_actividad', a.id_actividad,
        'nombre', a.nombre,
        'descripcion', a.descripcion,
        'fecha_ini', a.fecha_ini,
        'fecha_fin', a.fecha_fin,
        'plazas', a.plazas,
        'id_instalacion', a.id_instalacion,
        'id_disciplina', a.id_disciplina,
        'id_monitor', a.id_monitor
    ),
    COALESCE(
        jsonb_agg(
            jsonb_build_object(
                'id_deportista', ins.id_deportista,
                'fecha_inscripcion', ins.fecha_inscripcion
            )
        ) FILTER (WHERE ins.id_deportista IS NOT NULL),
        '[]'::jsonb
    )
FROM relacional.actividad a
LEFT JOIN relacional.inscripcion ins
    ON ins.id_actividad = a.id_actividad
GROUP BY
    a.id_actividad,
    a.nombre,
    a.descripcion,
    a.fecha_ini,
    a.fecha_fin,
    a.plazas,
    a.id_instalacion,
    a.id_disciplina,
    a.id_monitor;

INSERT INTO exjson.usuario
SELECT
    u.id_usuario,
    jsonb_build_object(
        'id_usuario', u.id_usuario,
        'nombre', u.nombre,
        'apellidos', u.apellidos,
        'correo', u.correo,
        'dir_calle', u.dir_calle,
        'dir_numero', u.dir_numero,
        'dir_piso', u.dir_piso,
        'id_campus', u.id_campus,
        'ubicacion', ST_AsGeoJSON(u.ubicacion)::jsonb
    )
FROM relacional.usuario u;

INSERT INTO exjson.deportista
SELECT
    d.id_usuario,
    jsonb_build_object(
        'id_usuario', d.id_usuario,
        'elite', d.elite
    )
FROM relacional.deportista d;

-- Índices espaciales funcionales sobre GeoJSON
CREATE INDEX IF NOT EXISTS idx_exjson_usuario_ubicacion_geog
ON exjson.usuario
USING GIST ((ST_GeomFromGeoJSON((usuario->>'ubicacion'))::geography));

CREATE INDEX IF NOT EXISTS idx_exjson_act_instalacion_ubicacion_geog
ON exjson.actividad_agregado
USING GIST ((ST_GeomFromGeoJSON((instalacion->>'ubicacion'))::geography));

SELECT 'actividad_agregado', COUNT(*)
FROM exjson.actividad_agregado
UNION ALL
SELECT 'utiliza_agregado', COUNT(*)
FROM exjson.utiliza_agregado
UNION ALL
SELECT 'inscripcion_agregado', COUNT(*)
FROM exjson.inscripcion_agregado
UNION ALL
SELECT 'usuario', COUNT(*)
FROM exjson.usuario
UNION ALL
SELECT 'deportista', COUNT(*)
FROM exjson.deportista;