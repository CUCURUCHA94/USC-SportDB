// 1. OCUPACIÓN DAS ACTIVIDADES
MATCH (a:Actividad)
OPTIONAL MATCH (:Deportista)-[i:INSCRITO_EN]->(a)

WITH a,
count(i) AS inscritos

RETURN a.nombre AS actividad,
a.plazas AS plazas,
inscritos,
a.plazas - inscritos AS plazas_libres,
round(100.0 * inscritos / a.plazas,2) AS ocupacion
ORDER BY ocupacion DESC;



// 2. INSTALACIÓNS CON MAIOR USO DE MATERIAL
MATCH (a:Actividad)-[u:UTILIZA]->(m:Material)

WITH a,
sum(u.cantidad_utilizada) AS total_utilizado

WHERE total_utilizado > 10

MATCH (a)-[:SE_REALIZA_EN]->(i:Instalacion)

RETURN i.nombre AS instalacion,
count(*) AS numero_act,
sum(total_utilizado) AS total_material,
avg(total_utilizado) AS media_material
ORDER BY total_material DESC;



// 3. DISCIPLINA CON MÁIS ACTIVIDADE NA SUBÁRBORE RELACIÓN REFLEXIVA
MATCH p=(d:Disciplina {id:1})
<-[:SUBDISCIPLINA_DE*0..]-
(h:Disciplina)

OPTIONAL MATCH (a:Actividad)-[:DE_DISCIPLINA]->(h)

RETURN h.nombre AS disciplina,
length(p) AS profundidad,
count(a) AS num_actividades
ORDER BY profundidad DESC,
num_actividades DESC
LIMIT 1;


// 4. NAVEGACIÓN ASCENDENTE NA XERARQUÍA

MATCH (a:Actividad {id:1})
-[:DE_DISCIPLINA]->
(d:Disciplina)

MATCH p=(d)-[:SUBDISCIPLINA_DE*0..]->(padre)

RETURN padre.id,
padre.nombre,
length(p) AS profundidad
ORDER BY profundidad;



// 5. BUSCA TEXTUAL EN ACTIVIDADES
MATCH (a:Actividad)-[:SE_REALIZA_EN]->(i:Instalacion)
MATCH (a)-[:DE_DISCIPLINA]->(d:Disciplina)

WHERE toLower(a.nombre)
CONTAINS "sesión"

WITH i,d,
count(*) AS num_actividades,
avg(a.plazas) AS media_plazas

WHERE media_plazas > 50

RETURN i.nombre AS instalacion,
d.nombre AS disciplina,
num_actividades,
media_plazas
ORDER BY media_plazas DESC;



// 6. BUSCA TEXTUAL SOBRE MATERIAIS
MATCH (m:Material)

WHERE toLower(m.descripcion)
CONTAINS "telemetría"

MATCH (m)-[:UBICADO_EN]->(i:Instalacion)

WITH i,
count(m) AS tipos_material,
sum(m.cantidad_total) AS cantidad_total,
sum(m.cantidad_disponible) AS cantidad_disponible

RETURN i.nombre AS instalacion,
tipos_material,
cantidad_total,
cantidad_disponible;



// 7. EXEMPLO EXTRA DE NAVEGACIÓN RECURSIVA
MATCH p=(d:Disciplina {id:1})
<-[:SUBDISCIPLINA_DE*]-
(sub:Disciplina)

RETURN p;
