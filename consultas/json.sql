-- nombre: ocupacion_actividades
SELECT
    a.actividad->>'nombre' AS nombre,
    (a.actividad->>'plazas')::INTEGER AS plazas,
    jsonb_array_length(i.inscripciones) AS inscritos,
    (a.actividad->>'plazas')::INTEGER -
        jsonb_array_length(i.inscripciones) AS plazas_libres,
    ROUND(
        100.0 * jsonb_array_length(i.inscripciones) /
        NULLIF((a.actividad->>'plazas')::INTEGER, 0), 2
    ) AS ocupacion
FROM exjson.actividad_agregado a
    JOIN exjson.inscripcion_agregado i
        ON i.id_actividad = a.id_actividad
ORDER BY ocupacion DESC NULLS LAST;


-- nombre: instalaciones_material
WITH material_utilizado AS (
    SELECT
        ua.id_instalacion,
        mat->>'id_material' AS id_material,
        SUM((u->>'cantidad_utilizada')::INTEGER) AS total_utilizado
    FROM exjson.utiliza_agregado ua
        CROSS JOIN LATERAL jsonb_array_elements(ua.materiales) mat
        CROSS JOIN LATERAL jsonb_array_elements(mat->'utilizaciones') u
    GROUP BY ua.id_instalacion, mat->>'id_material'
),
act_filtradas AS (
    SELECT
        (a.instalacion->>'id_instalacion')::INTEGER AS id_instalacion,
        a.instalacion->>'nombre' AS nombre,
        m.total_utilizado
    FROM material_utilizado m
        JOIN exjson.actividad_agregado a
            ON (a.instalacion->>'id_instalacion')::INTEGER = m.id_instalacion
    WHERE m.total_utilizado > $1
)
SELECT
    nombre,
    COUNT(*) AS numero_act,
    SUM(total_utilizado) AS total_mat_usado,
    ROUND(AVG(total_utilizado), 2) AS media_material_por_actividad
FROM act_filtradas
GROUP BY id_instalacion, nombre
ORDER BY total_mat_usado DESC, numero_act DESC, nombre DESC;


-- nombre: disciplina_descendiente
WITH RECURSIVE disciplinas AS (
    SELECT DISTINCT
        (disciplina->>'id_disciplina')::INTEGER AS id_disciplina,
        disciplina->>'nombre' AS nombre,
        (disciplina->>'disciplina_padre')::INTEGER AS disciplina_padre
    FROM exjson.actividad_agregado
),
descendientes AS (
    -- CASO BASE: Hijos directos
    SELECT
        d.id_disciplina,
        d.nombre,
        d.disciplina_padre,
        1 AS profundidad,
        ARRAY[d.nombre]::TEXT[] AS camino
    FROM disciplinas d
    WHERE d.disciplina_padre = $1 OR d.id_disciplina = $1
    UNION ALL
    -- CASO RECURSIVO: Hijos de hijos
    SELECT
        d.id_disciplina,
        d.nombre,
        d.disciplina_padre,
        h.profundidad + 1,
        array_append(h.camino, d.nombre)
    FROM disciplinas d
        JOIN descendientes h
            ON d.disciplina_padre = h.id_disciplina
),
estadisticas AS (
    SELECT
        h.id_disciplina,
        h.nombre,
        h.profundidad,
        h.camino,
        COUNT(a.id_actividad) AS num_actividades
    FROM descendientes h
        LEFT JOIN exjson.actividad_agregado a
            ON (a.disciplina->>'id_disciplina')::INTEGER = h.id_disciplina
    GROUP BY h.id_disciplina, h.nombre, h.profundidad, h.camino
)
SELECT
    nombre,
    profundidad AS profundidad_desde,
    array_to_string(camino, ' > ') AS camino,
    num_actividades
FROM estadisticas
ORDER BY profundidad DESC, num_actividades DESC
LIMIT 1;


-- nombre: disciplina_ascendente
WITH RECURSIVE disciplinas AS (
    SELECT DISTINCT
        (disciplina->>'id_disciplina')::INTEGER AS id_disciplina,
        disciplina->>'nombre' AS nombre,
        (disciplina->>'disciplina_padre')::INTEGER AS disciplina_padre
    FROM exjson.actividad_agregado
),
ascendentes AS (
    -- CASO BASE: Propia disciplina
    SELECT
        (a.disciplina->>'id_disciplina')::INTEGER AS id_disciplina,
        a.disciplina->>'nombre' AS nombre,
        (a.disciplina->>'disciplina_padre')::INTEGER AS disciplina_padre
    FROM exjson.actividad_agregado a
    WHERE a.id_actividad = $1
    UNION ALL
    -- CASO RECURSIVO: Hasta la raíz
    SELECT
        padre.id_disciplina,
        padre.nombre,
        padre.disciplina_padre
    FROM disciplinas padre
        JOIN ascendentes j
            ON padre.id_disciplina = j.disciplina_padre
),
ocupacion_actividades AS (
    -- Ocupación de las actividades
    SELECT
        a.id_actividad,
        a.actividad->>'nombre' AS nombre,
        (a.disciplina->>'id_disciplina')::INTEGER AS id_disciplina,
        (a.actividad->>'plazas')::INTEGER AS plazas,
        ROUND(
            100.0 * jsonb_array_length(i.inscripciones) /
            NULLIF((a.actividad->>'plazas')::INTEGER, 0), 2
        ) AS ocupacion
    FROM exjson.actividad_agregado a
        JOIN exjson.inscripcion_agregado i
            ON i.id_actividad = a.id_actividad
),
media_disciplinas AS (
    -- Ocupación media de disciplinas
    SELECT
        id_disciplina,
        ROUND(AVG(ocupacion), 2) AS ocupacion_media
    FROM ocupacion_actividades
    GROUP BY id_disciplina
),
material_utilizado AS (
    -- Total de material utilizado por actividad
    SELECT
        (u->>'id_actividad')::INTEGER AS id_actividad,
        SUM((u->>'cantidad_utilizada')::INTEGER) AS total_utilizado
    FROM exjson.utiliza_agregado ua
        CROSS JOIN LATERAL jsonb_array_elements(ua.materiales) mat
        CROSS JOIN LATERAL jsonb_array_elements(mat->'utilizaciones') u
    GROUP BY (u->>'id_actividad')::INTEGER
),
mejor_actividad AS (
    -- Actividad con mayor ocupación
    SELECT
        oa.id_actividad,
        oa.nombre,
        oa.ocupacion
    FROM ocupacion_actividades oa
        LEFT JOIN material_utilizado m
            ON m.id_actividad = oa.id_actividad
    WHERE oa.id_disciplina = (
        SELECT (disciplina->>'id_disciplina')::INTEGER
        FROM exjson.actividad_agregado
        WHERE id_actividad = $1
    )
    ORDER BY
        oa.ocupacion DESC NULLS LAST,
        COALESCE(m.total_utilizado, 0) ASC
    LIMIT 1
)
SELECT
    aa.id_disciplina AS id,
    aa.nombre,
    'Disciplina' AS tipo,
    md.ocupacion_media AS ocupacion
FROM ascendentes aa
    LEFT JOIN media_disciplinas md
        ON md.id_disciplina = aa.id_disciplina
UNION
SELECT
    id_actividad AS id,
    nombre,
    'Actividad con mayor ocupación' AS tipo,
    ocupacion
FROM mejor_actividad;


-- nombre: actividades_descripcion
SELECT
    a.instalacion->>'nombre' AS instalacion,
    a.disciplina->>'nombre' AS disciplina,
    COUNT(*) AS num_actividades,
    ROUND(AVG((a.actividad->>'plazas')::INTEGER), 2) AS media_plazas
FROM exjson.actividad_agregado a
WHERE a.actividad->>'descripcion' ILIKE '%' || $1 || '%'
GROUP BY
    a.instalacion->>'nombre',
    a.disciplina->>'nombre'
HAVING AVG((a.actividad->>'plazas')::INTEGER) > $2
ORDER BY media_plazas DESC;


-- nombre: material_descripcion
WITH materiales AS (
    SELECT
        ua.id_instalacion,
        ua.instalacion->>'nombre' AS instalacion,
        (mat->>'id_material')::INTEGER AS id_material,
        mat->>'descripcion' AS descripcion,
        (mat->>'cantidad_total')::INTEGER AS cantidad_total,
        (mat->>'cantidad_disponible')::INTEGER AS cantidad_disponible,
        COALESCE((
            SELECT SUM((u->>'cantidad_utilizada')::INTEGER)
            FROM jsonb_array_elements(mat->'utilizaciones') u
        ), 0) AS total_utilizado
    FROM exjson.utiliza_agregado ua
        CROSS JOIN LATERAL jsonb_array_elements(ua.materiales) mat
),
material_filtrado AS (
    SELECT
        id_instalacion,
        instalacion,
        id_material,
        cantidad_total,
        cantidad_disponible,
        total_utilizado,
        100.0 * total_utilizado /
            NULLIF(cantidad_total, 0) AS porcentaje_utilizacion
    FROM materiales
    WHERE descripcion ILIKE '%' || $1 || '%'
),
resumen AS (
    SELECT
        id_instalacion,
        instalacion,
        COUNT(id_material) AS tipos_material,
        SUM(cantidad_total) AS cantidad_total,
        SUM(cantidad_disponible) AS cantidad_disponible,
        SUM(total_utilizado) AS cantidad_utilizada,
        ROUND(AVG(porcentaje_utilizacion), 2) AS media_utilizacion_pct
    FROM material_filtrado
    GROUP BY id_instalacion, instalacion
),
extremos AS (
    SELECT
        MAX(cantidad_disponible) AS max_disponible,
        MIN(cantidad_disponible) AS min_disponible
    FROM resumen
)
SELECT
    r.*,
    'Mayor disponibilidad' AS categoria
FROM resumen r
    CROSS JOIN extremos e
WHERE r.cantidad_disponible = e.max_disponible
UNION
SELECT
    r.*,
    'Menor disponibilidad' AS categoria
FROM resumen r
    CROSS JOIN extremos e
WHERE r.cantidad_disponible = e.min_disponible
ORDER BY categoria, instalacion;



-- nombre: usuarios_campus
WITH campus_distintos AS (
    SELECT DISTINCT
        (campus->>'id_campus')::INTEGER AS id_campus,
        campus->>'nombre' AS nombre,
        ST_GeomFromGeoJSON(campus->>'ubicacion') AS ubicacion
    FROM exjson.actividad_agregado
)
SELECT
    u.usuario->>'nombre' AS nombre,
    u.usuario->>'apellidos' AS apellidos,
    c.nombre AS campus,
    ROUND(
        ST_Distance(
            ST_GeomFromGeoJSON(u.usuario->>'ubicacion')::geography,
            ST_Centroid(c.ubicacion)::geography
        )::numeric,
        2
    ) AS distancia_metros
FROM exjson.usuario u
JOIN campus_distintos c
    ON c.id_campus = (u.usuario->>'id_campus')::INTEGER
WHERE ST_DWithin(
    ST_GeomFromGeoJSON(u.usuario->>'ubicacion')::geography,
    ST_Centroid(c.ubicacion)::geography,
    $1
)
ORDER BY distancia_metros;

-- nombre: actividades_cercanas
SELECT
    u.usuario->>'nombre' AS nombre,
    u.usuario->>'apellidos' AS apellidos,
    a.disciplina->>'nombre' AS disciplina,
    COUNT(DISTINCT a.id_actividad) AS actividades_cercanas,
    COUNT(DISTINCT (a.instalacion->>'id_instalacion')::INTEGER) AS instalaciones_disponibles,
    ROUND(
        MIN(
            ST_Distance(
                ST_GeomFromGeoJSON(u.usuario->>'ubicacion')::geography,
                ST_GeomFromGeoJSON(a.instalacion->>'ubicacion')::geography
            )
        )::numeric,
        2
    ) AS distancia_minima_metros
FROM exjson.usuario u
JOIN exjson.actividad_agregado a
    ON ST_DWithin(
        ST_GeomFromGeoJSON(u.usuario->>'ubicacion')::geography,
        ST_GeomFromGeoJSON(a.instalacion->>'ubicacion')::geography,
        $1
    )
WHERE (a.disciplina->>'id_disciplina')::INTEGER = $2
GROUP BY
    u.id_usuario,
    u.usuario->>'nombre',
    u.usuario->>'apellidos',
    a.disciplina->>'id_disciplina',
    a.disciplina->>'nombre'
ORDER BY actividades_cercanas DESC;