// nombre: ocupacion_actividades
MATCH (a:Actividad)
OPTIONAL MATCH (:Deportista)-[i:INSCRITO_EN]->(a)        //OPTIONAL MATCH, equivalente ao LEFT JOIN.
WITH a, count(i) AS inscritos
RETURN a.nombre AS nombre, a.plazas AS plazas, inscritos, a.plazas - inscritos AS plazas_libres,
CASE
      WHEN a.plazas IS NULL OR a.plazas = 0 THEN null
      ELSE round(100.0 * inscritos / a.plazas, 2)
END AS ocupacion

ORDER BY ocupacion DESC, plazas DESC;





// -- nombre: instalaciones_material
MATCH (a:Actividad)-[u:UTILIZA]->(:Material)
WITH a, sum(u.cantidad_utilizada) AS total_utilizado

WHERE total_utilizado > 10
MATCH (a)-[:SE_REALIZA_EN]->(i:Instalacion)

WITH i, count(*) AS numero_act, sum(total_utilizado) AS total_mat_usado, round(avg(total_utilizado), 2) AS media_material_por_actividad
RETURN i.nombre AS nombre, numero_act, total_mat_usado, media_material_por_actividad

ORDER BY total_mat_usado DESC;





// -- nombre: disciplina_descendiente
MATCH p=(d:Disciplina {id:1}) <-[:SUBDISCIPLINA_DE*0..]- (h:Disciplina)
OPTIONAL MATCH (a:Actividad)-[:DE_DISCIPLINA]->(h)

WITH h, p, count(a) AS num_actividades

RETURN h.nombre AS nombre, length(p) AS profundidad_desde,
       reduce( camino = "", nodo IN reverse(nodes(p)) | camino + CASE WHEN camino = "" THEN "" ELSE " > " END + nodo.nombre )
       AS camino, num_actividades

ORDER BY profundidad_desde DESC, num_actividades DESC

LIMIT 1;





// -- nombre: disciplina_ascendente
MATCH (aInicial:Actividad {id:1})-[:DE_DISCIPLINA]->(dInicial:Disciplina)

// Recuperar a disciplina e os seus antecesores
MATCH (dInicial)-[:SUBDISCIPLINA_DE*0..]->(antecesor)

// Calcular a ocupación media das actividades de cada antecesor
OPTIONAL MATCH (act:Actividad)-[:DE_DISCIPLINA]->(antecesor)
OPTIONAL MATCH (:Deportista)-[ins:INSCRITO_EN]->(act)

WITH dInicial, antecesor, act, count(ins) AS inscritos
WITH dInicial, antecesor, avg( CASE WHEN act.plazas IS NULL OR act.plazas = 0 THEN null ELSE 100.0 * inscritos / act.plazas END ) AS ocupacion_media
WITH dInicial, collect({ id: antecesor.id, nombre: antecesor.nombre, tipo: "Disciplina", ocupacion: round(ocupacion_media, 2) }) AS ascendentes

// Actividades da mesma disciplina
MATCH (a:Actividad)-[:DE_DISCIPLINA]->(dInicial)
OPTIONAL MATCH (:Deportista)-[ins:INSCRITO_EN]->(a)

WITH ascendentes, a, count(ins) AS inscritos
OPTIONAL MATCH (a)-[u:UTILIZA]->(:Material)

WITH ascendentes, a, inscritos, coalesce(sum(u.cantidad_utilizada), 0) AS material_utilizado

WITH ascendentes, a, material_utilizado,
CASE
      WHEN a.plazas IS NULL OR a.plazas = 0 THEN null
      ELSE round(100.0 * inscritos / a.plazas, 2)
END AS ocupacion

ORDER BY ocupacion DESC, material_utilizado ASC

WITH ascendentes, collect({id: a.id, nombre: a.nombre, tipo: "Actividad mas ocupación", ocupacion: ocupacion })[0] AS mejor

UNWIND ascendentes + [mejor] AS resultado

RETURN DISTINCT resultado.id AS id, resultado.nombre AS nombre, resultado.tipo AS tipo, resultado.ocupacion AS ocupacion;





// -- nombre: actividades_descripcion

MATCH (a:Actividad)-[:SE_REALIZA_EN]->(i:Instalacion)
MATCH (a)-[:DE_DISCIPLINA]->(d:Disciplina)

WHERE toLower(a.descripcion) CONTAINS "neuromuscular"

WITH i.nombre AS instalacion, d.nombre AS disciplina, count(*) AS num_actividades, avg(a.plazas) AS media
WHERE media > 50

RETURN instalacion, disciplina, num_actividades, round(media, 2) AS media_plazas
ORDER BY media_plazas DESC;





// -- nombre: material_descripcion
MATCH (m:Material)-[:UBICADO_EN]->(i:Instalacion)
WHERE toLower(m.descripcion) CONTAINS "telemetría"

OPTIONAL MATCH ()-[u:UTILIZA]->(m)

WITH i, m, sum(u.cantidad_utilizada) AS usado
WITH i.nombre AS instalacion, count(*) AS tipos_material, sum(m.cantidad_total) AS cantidad_total, sum(m.cantidad_disponible) AS cantidad_disponible, sum(usado) AS cantidad_utilizada,
     round(avg(CASE WHEN m.cantidad_total > 0 THEN 100.0 * usado / m.cantidad_total ELSE null END), 2) AS media_utilizacion_pct

WITH collect({ instalacion: instalacion, tipos: tipos_material, total: cantidad_total, disponible: cantidad_disponible, utilizado: cantidad_utilizada, media: media_utilizacion_pct
             }) AS datos

             UNWIND datos AS x
WITH datos, min(x.disponible) AS minimo, max(x.disponible) AS maximo

UNWIND datos AS x
WITH x, minimo, maximo
WHERE x.disponible IN [minimo, maximo]

RETURN x.instalacion AS instalacion, x.tipos AS tipos_material, x.total AS cantidad_total, x.disponible AS cantidad_disponible,
       x.utilizado AS cantidad_utilizada, x.media AS media_utilizacion_pct,

CASE WHEN x.disponible = maximo THEN "Mayor disponibilidad"
ELSE "Menor disponibilidad" END AS categoria;





// -- nombre: usuarios_campus
MATCH (u:Usuario)-[:PERTENECE_A]->(c:Campus)
WITH u, c, point.distance(u.ubicacion, c.ubicacion) AS distancia
WHERE distancia <= 1000
RETURN u.nombre AS nombre, u.apellidos AS apellidos, c.nombre AS campus, round(distancia, 2) AS distancia_metros
ORDER BY distancia_metros;





// -- nombre: actividades_cercanas
MATCH (d:Disciplina {id:5})
MATCH (a:Actividad)-[:DE_DISCIPLINA]->(d)
MATCH (a)-[:SE_REALIZA_EN]->(i:Instalacion)

WITH d, i, collect(DISTINCT a) AS actividades
MATCH (u:Usuario)

WHERE u.ubicacion IS NOT NULL
AND i.ubicacion IS NOT NULL
AND point.distance(u.ubicacion, i.ubicacion) <= 500

WITH u, d, i, actividades, point.distance(u.ubicacion, i.ubicacion) AS distancia
WITH u, d, count(DISTINCT i) AS instalaciones_disponibles, min(distancia) AS distancia_minima_metros, collect(actividades) AS listas_actividades
UNWIND listas_actividades AS lista
UNWIND lista AS actividad

WITH u, d, instalaciones_disponibles, distancia_minima_metros, count(DISTINCT actividad) AS actividades_cercanas
RETURN u.nombre AS nombre, u.apellidos AS apellidos, d.nombre AS disciplina, actividades_cercanas, instalaciones_disponibles, round(distancia_minima_metros, 2) AS distancia_minima_metros

ORDER BY actividades_cercanas DESC;
