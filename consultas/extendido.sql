-- nombre: ocupacion_actividades
SELECT
    (a.actividad).nombre AS nombre,
    (a.actividad).plazas AS plazas,
    COUNT((i.inscripcion).id_deportista) AS inscritos,
    (a.actividad).plazas - COUNT((i.inscripcion).id_deportista) AS plazas_libres,
    ROUND(
        100.0 * COUNT((i.inscripcion).id_deportista) /
        NULLIF((a.actividad).plazas, 0), 2
    ) AS ocupacion
FROM extendido.actividad_agregado a
LEFT JOIN extendido.inscripcion_agregado i
    ON (i.actividad).id_actividad = a.id_actividad
GROUP BY a.id_actividad, a.actividad
ORDER BY ocupacion DESC NULLS LAST;


-- nombre: instalaciones_material
WITH act_filtradas AS (
    SELECT
        (u.utiliza).id_actividad AS id_actividad,
        (u.instalacion).id_instalacion AS id_instalacion,
        (u.instalacion).nombre AS nombre,
        SUM((u.utiliza).cantidad_utilizada) AS total_utilizado
    FROM extendido.utiliza_agregado u
    GROUP BY
        (u.utiliza).id_actividad,
        (u.instalacion).id_instalacion,
        (u.instalacion).nombre
    HAVING SUM((u.utiliza).cantidad_utilizada) > $1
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
        (disciplina).id_disciplina AS id_disciplina,
        (disciplina).nombre AS nombre,
        (disciplina).disciplina_padre AS disciplina_padre
    FROM extendido.actividad_agregado
),
descendientes AS (
    SELECT
        id_disciplina,
        nombre,
        disciplina_padre,
        1 AS profundidad,
        ARRAY[nombre]::text[] AS camino
    FROM disciplinas
    WHERE disciplina_padre = $1
       OR id_disciplina = $1
    UNION ALL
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
    LEFT JOIN extendido.actividad_agregado a
        ON (a.disciplina).id_disciplina = h.id_disciplina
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
        (disciplina).id_disciplina AS id_disciplina,
        (disciplina).nombre AS nombre,
        (disciplina).disciplina_padre AS disciplina_padre
    FROM extendido.actividad_agregado
),
ascendentes AS (
    SELECT
        (disciplina).id_disciplina AS id_disciplina,
        (disciplina).nombre AS nombre,
        (disciplina).disciplina_padre AS disciplina_padre
    FROM extendido.actividad_agregado
    WHERE id_actividad = $1
    UNION ALL
    SELECT
        p.id_disciplina,
        p.nombre,
        p.disciplina_padre
    FROM disciplinas p
    JOIN ascendentes a
        ON p.id_disciplina = a.disciplina_padre
),
ocupacion_actividades AS (
    SELECT
        a.id_actividad,
        (a.actividad).nombre AS nombre,
        (a.disciplina).id_disciplina AS id_disciplina,
        (a.actividad).plazas AS plazas,
        ROUND(
            100.0 * COUNT((i.inscripcion).id_deportista) /
            NULLIF((a.actividad).plazas, 0), 2
        ) AS ocupacion
    FROM extendido.actividad_agregado a
    LEFT JOIN extendido.inscripcion_agregado i
        ON (i.actividad).id_actividad = a.id_actividad
    GROUP BY a.id_actividad, a.actividad, a.disciplina
),
media_disciplinas AS (
    SELECT
        id_disciplina,
        ROUND(AVG(ocupacion), 2) AS ocupacion_media
    FROM ocupacion_actividades
    GROUP BY id_disciplina
),
material_utilizado AS (
    SELECT
        (utiliza).id_actividad AS id_actividad,
        SUM((utiliza).cantidad_utilizada) AS total_utilizado
    FROM extendido.utiliza_agregado
    GROUP BY (utiliza).id_actividad
),
mejor_actividad AS (
    SELECT
        oa.id_actividad,
        oa.nombre,
        oa.ocupacion
    FROM ocupacion_actividades oa
    LEFT JOIN material_utilizado m
        ON m.id_actividad = oa.id_actividad
    WHERE oa.id_disciplina = (
        SELECT (disciplina).id_disciplina
        FROM extendido.actividad_agregado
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
    (a.instalacion).nombre AS instalacion,
    (a.disciplina).nombre AS disciplina,
    COUNT(*) AS num_actividades,
    ROUND(AVG((a.actividad).plazas), 2) AS media_plazas
FROM extendido.actividad_agregado a
WHERE (a.actividad).descripcion ILIKE '%' || $1 || '%'
GROUP BY
    (a.instalacion).nombre,
    (a.disciplina).nombre
HAVING AVG((a.actividad).plazas) > $2
ORDER BY media_plazas DESC;


-- nombre: material_descripcion
WITH materiales AS (
    SELECT
        (material).id_material AS id_material,
        (material).id_instalacion AS id_instalacion,
        (material).nombre AS nombre_material,
        (material).descripcion AS descripcion,
        (material).cantidad_total AS cantidad_total,
        (material).cantidad_disponible AS cantidad_disponible,
        (instalacion).nombre AS instalacion,
        SUM((utiliza).cantidad_utilizada) AS total_utilizado
    FROM extendido.utiliza_agregado
    GROUP BY
        (material).id_material,
        (material).id_instalacion,
        (material).nombre,
        (material).descripcion,
        (material).cantidad_total,
        (material).cantidad_disponible,
        (instalacion).nombre
),
material_filtrado AS (
    SELECT
        *,
        100.0 * total_utilizado / NULLIF(cantidad_total, 0)
            AS porcentaje_utilizacion
    FROM materiales
    WHERE descripcion ILIKE '%' || $1 || '%'
),
resumen AS (
    SELECT
        id_instalacion,
        instalacion,
        COUNT(*) AS tipos_material,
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
SELECT
    (u.usuario).nombre AS nombre,
    (u.usuario).apellidos AS apellidos,
    (a.campus).nombre AS campus,
    ROUND(
        ST_Distance(
            (u.usuario).ubicacion::geography,
            ST_Centroid((a.campus).ubicacion)::geography
        )::numeric,
        2
    ) AS distancia_metros
FROM extendido.usuario u
JOIN extendido.actividad_agregado a
    ON (a.campus).id_campus = (u.usuario).id_campus
WHERE ST_DWithin(
    (u.usuario).ubicacion::geography,
    ST_Centroid((a.campus).ubicacion)::geography,
    $1
)
GROUP BY
    u.id_usuario,
    (u.usuario).nombre,
    (u.usuario).apellidos,
    (a.campus).id_campus,
    (a.campus).nombre,
    (u.usuario).ubicacion,
    (a.campus).ubicacion
ORDER BY distancia_metros;

-- nombre: actividades_cercanas
SELECT
    (u.usuario).nombre AS nombre,
    (u.usuario).apellidos AS apellidos,
    (a.disciplina).nombre AS disciplina,
    COUNT(DISTINCT a.id_actividad) AS actividades_cercanas,
    COUNT(DISTINCT (a.instalacion).id_instalacion) AS instalaciones_disponibles,
    ROUND(
        MIN(
            ST_Distance(
                (u.usuario).ubicacion::geography,
                (a.instalacion).ubicacion::geography
            )
        )::numeric,
        2
    ) AS distancia_minima_metros
FROM extendido.usuario u
JOIN extendido.actividad_agregado a
    ON ST_DWithin(
        (u.usuario).ubicacion::geography,
        (a.instalacion).ubicacion::geography,
        $1
    )
WHERE (a.disciplina).id_disciplina = $2
GROUP BY
    u.id_usuario,
    (u.usuario).nombre,
    (u.usuario).apellidos,
    (a.disciplina).id_disciplina,
    (a.disciplina).nombre
ORDER BY actividades_cercanas DESC;