-- nombre: ocupacion_actividades
SELECT a.nombre, a.plazas,
    COUNT(i.id_deportista) AS inscritos,
    a.plazas - COUNT(i.id_deportista) AS plazas_libres,
    ROUND(100.0 * COUNT(i.id_deportista) / NULLIF(a.plazas, 0), 2) AS ocupacion
FROM relacional.actividad a
    LEFT JOIN relacional.inscripcion i ON (i.id_actividad = a.id_actividad)
GROUP BY a.id_actividad, a.nombre, a.plazas
ORDER BY ocupacion DESC NULLS LAST;


-- nombre: instalaciones_material
WITH material_utilizado AS ( --Tabla temporal 1: agrupado por actividad
    SELECT id_actividad, SUM(cantidad_utilizada) AS total_utilizado
    FROM relacional.utiliza
    GROUP BY id_actividad
    ),
act_filtradas AS ( --Tabla temporal 2: actividad + material total > umbral
    SELECT a.id_instalacion, m.total_utilizado
    FROM relacional.actividad a
        JOIN material_utilizado m  ON (m.id_actividad = a.id_actividad)
    WHERE m.total_utilizado > $1 --UMBRAL
    ) --UMBRAL
SELECT i.nombre, COUNT(*) AS numero_act, --Instalación filtradas
    SUM(af.total_utilizado) AS total_mat_usado,
    ROUND(AVG(af.total_utilizado), 2) AS media_material_por_actividad
FROM act_filtradas af
    JOIN relacional.instalacion i ON (i.id_instalacion = af.id_instalacion)
GROUP BY i.id_instalacion, i.nombre --Junto actividades
ORDER BY total_mat_usado DESC, numero_act DESC, i.nombre DESC;


-- nombre: disciplina_descendiente
WITH RECURSIVE descendientes AS ( --Tabla 1: Union de todos descendientes
	--CASO BASE: Hijos directos
    SELECT d.id_disciplina, d.nombre, d.disciplina_padre,
        1 AS profundidad, --Establezco profundidad
        ARRAY[d.nombre]::text[] AS camino
    FROM relacional.disciplina d
    WHERE d.disciplina_padre = $1 OR d.id_disciplina = $1 --DISCIPLINA
    UNION ALL --Se une a si mismo añadiendo prof.
    --CASO REC: Hijos de hijos
    SELECT d.id_disciplina, d.nombre, d.disciplina_padre, 
        h.profundidad + 1, array_append(h.camino, d.nombre)
    FROM relacional.disciplina d
        JOIN descendientes h ON d.disciplina_padre = h.id_disciplina
    ),
estadisticas AS ( --Tabla 2: actividad de descendientes
    SELECT h.id_disciplina, h.nombre, h.profundidad,
        h.camino, COUNT(a.id_actividad) AS num_actividades
    FROM descendientes h
        LEFT JOIN relacional.actividad a ON a.id_disciplina = h.id_disciplina
    GROUP BY h.id_disciplina, h.nombre, h.profundidad, h.camino
    )
SELECT nombre, profundidad AS profundidad_desde,
	array_to_string(camino, ' > ') AS camino, num_actividades
FROM estadisticas
ORDER BY profundidad DESC, num_actividades DESC
LIMIT 1; --Devuelve el mayor (top1)


-- -- nombre: disciplina_ascendente
-- WITH RECURSIVE ascendentes AS ( --Tabla 1: Union ascendentes
--     --CASO BASE: la propia disciplina
--     SELECT d.id_disciplina, d.nombre, d.disciplina_padre, 0 AS nivel
--     FROM relacional.actividad a
--         JOIN relacional.disciplina d ON d.id_disciplina = a.id_disciplina
--     WHERE a.id_actividad = $1 --ACTIVIDAD
--     UNION ALL
--     --CASO REC: Hasta la superior
--     SELECT padre.id_disciplina, padre.nombre, padre.disciplina_padre, j.nivel + 1
--     FROM relacional.disciplina padre
--         JOIN ascententes j ON padre.id_disciplina = j.disciplina_padre
--     ),
-- hermanas AS ( --Tabla 2: actividades + inscripciones de x disciplina
--     SELECT a.id_actividad, a.nombre, a.id_disciplina,
--         a.plazas, COUNT(i.id_deportista) AS inscritos
--     FROM relacional.actividad a
--         LEFT JOIN relacional.inscripcion i  ON i.id_actividad = a.id_actividad
--     WHERE a.id_disciplina = (SELECT id_disciplina
--                                 FROM relacional.actividad
--                                 WHERE id_actividad = $1) --ACTIVIDAD
--     GROUP BY a.id_actividad, a.nombre, a.id_disciplina, a.plazas
--     ),
-- material_utilizado AS (
--     SELECT id_actividad, SUM(cantidad_utilizada) AS total_utilizado
--     FROM relacional.utiliza
--     GROUP BY id_actividad
--     ),
-- mejor_actividad AS (
--     SELECT h.id_actividad,  h.nombre,
--         ROUND( 100.0 * h.inscritos / NULLIF(h.plazas, 0), 2) AS ocupacion
--     FROM hermanas h
--         LEFT JOIN material_utilizado m ON m.id_actividad = h.id_actividad
--     ORDER BY ocupacion DESC NULLS LAST, COALESCE(m.total_utilizado, 0) ASC
--     LIMIT 1                                --Si no tiene material pongo a 0
--     )
-- SELECT id_disciplina AS id, nombre, 'Disciplina' AS tipo,
--     nivel, NULL::numeric AS ocupacion
-- FROM jerarquia
-- UNION
-- SELECT id_actividad AS id, nombre, 
--     'Actividad con mayor ocupación' AS tipo,
--     NULL::integer AS nivel, ocupacion
-- FROM mejor_actividad;


-- nombre: disciplina_ascendente_con_media
WITH RECURSIVE ascendentes AS ( 
    -- CASO BASE: propia disciplina
    SELECT d.id_disciplina, d.nombre, d.disciplina_padre
    FROM relacional.actividad a
        JOIN relacional.disciplina d ON d.id_disciplina = a.id_disciplina
    WHERE a.id_actividad = $1 --ACTIVIDAD
    UNION ALL
    -- CASO REC: hasta la raiz
    SELECT padre.id_disciplina, padre.nombre, padre.disciplina_padre
    FROM relacional.disciplina padre
        JOIN ascendentes j ON padre.id_disciplina = j.disciplina_padre
    ),
ocupacion_actividades AS (
    --Ocupacion de las actividades
    SELECT a.id_actividad, a.nombre, a.id_disciplina, a.plazas,
        ROUND(100.0 * COUNT(i.id_deportista) / NULLIF(a.plazas, 0), 2) AS ocupacion
    FROM relacional.actividad a
        LEFT JOIN relacional.inscripcion i ON i.id_actividad = a.id_actividad
    GROUP BY a.id_actividad, a.nombre, a.id_disciplina, a.plazas
    ),
media_disciplinas AS (
    --Ocupacion media de disciplinas
    SELECT id_disciplina, ROUND(AVG(ocupacion), 2) AS ocupacion_media
    FROM ocupacion_actividades
    GROUP BY id_disciplina
    ),
material_utilizado AS (
    SELECT id_actividad, SUM(cantidad_utilizada) AS total_utilizado
    FROM relacional.utiliza
    GROUP BY id_actividad
    ),
mejor_actividad AS (
    --Mayor ocupacion actual
    SELECT oa.id_actividad, oa.nombre, oa.ocupacion
    FROM ocupacion_actividades oa
        LEFT JOIN material_utilizado m ON m.id_actividad = oa.id_actividad
    WHERE oa.id_disciplina = (SELECT id_disciplina FROM relacional.actividad WHERE id_actividad = $1)
    ORDER BY oa.ocupacion DESC NULLS LAST, COALESCE(m.total_utilizado, 0) ASC
    LIMIT 1
    )
SELECT aa.id_disciplina AS id, aa.nombre, 'Disciplina' AS tipo, md.ocupacion_media AS ocupacion
FROM ascendentes aa
    LEFT JOIN media_disciplinas md ON md.id_disciplina = aa.id_disciplina
UNION
SELECT id_actividad AS id, nombre, 'Actividad con mayor ocupación' AS tipo, ocupacion
    FROM mejor_actividad;





