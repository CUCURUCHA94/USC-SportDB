// INICIO

MATCH (n)
CALL (n) { DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS;

// RESTRICIONS

CREATE CONSTRAINT campus_id IF NOT EXISTS
FOR (c:Campus)
REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT usuario_id IF NOT EXISTS
FOR (u:Usuario)
REQUIRE u.id IS UNIQUE;

CREATE CONSTRAINT disciplina_id IF NOT EXISTS
FOR (d:Disciplina)
REQUIRE d.id IS UNIQUE;

CREATE CONSTRAINT instalacion_id IF NOT EXISTS
FOR (i:Instalacion)
REQUIRE i.id IS UNIQUE;

CREATE CONSTRAINT actividad_id IF NOT EXISTS
FOR (a:Actividad)
REQUIRE a.id IS UNIQUE;

CREATE CONSTRAINT material_id IF NOT EXISTS
FOR (m:Material)
REQUIRE m.id IS UNIQUE;


// CAMPUS

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT id_campus,nombre,localizacion,
      ST_X(ST_PointOnSurface(ubicacion)) AS lon,
      ST_Y(ST_PointOnSurface(ubicacion)) AS lat
  FROM relacional.campus"
)
YIELD row
CREATE (:Campus{
 id: row.id_campus,
 nombre: row.nombre,
 localizacion: row.localizacion,
 ubicacion: point({
   longitude: row.lon,
   latitude: row.lat
 })
});

// USUARIO

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus,
      ST_X(ubicacion) AS lon,
      ST_Y(ubicacion) AS lat
 FROM relacional.usuario"
)
YIELD row
CREATE (:Usuario{
 id: row.id_usuario,
 nombre: row.nombre,
 apellidos: row.apellidos,
 correo: row.correo,
 dir_calle: row.dir_calle,
 dir_numero: row.dir_numero,
 dir_piso: row.dir_piso,
 id_campus: row.id_campus,
 ubicacion: point({
   longitude: row.lon,
   latitude: row.lat
 })
});


// DISCIPLINA

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT *
  FROM relacional.disciplina"
)
YIELD row
CREATE (:Disciplina{
 id: row.id_disciplina,
 nombre: row.nombre,
 descripcion: row.descripcion,
 disciplina_padre: row.disciplina_padre
});


// INSTALACION

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT id_instalacion, nombre, capacidad, localizacion, superficie, id_campus,
      ST_X(ST_PointOnSurface(ubicacion)) AS lon,
      ST_Y(ST_PointOnSurface(ubicacion)) AS lat
  FROM relacional.instalacion"
)
YIELD row
CREATE (:Instalacion{
 id: row.id_instalacion,
 nombre: row.nombre,
 capacidad: row.capacidad,
 localizacion: row.localizacion,
 superficie: row.superficie,
 id_campus: row.id_campus,
 ubicacion: point({
   longitude: row.lon,
   latitude: row.lat
 })
});


// MATERIAL

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT *
  FROM relacional.material"
)
YIELD row
CREATE (:Material{
 id: row.id_material,
 nombre: row.nombre,
 descripcion: row.descripcion,
 cantidad_total: row.cantidad_total,
 cantidad_disponible: row.cantidad_disponible,
 id_instalacion: row.id_instalacion
});

// ACTIVIDAD

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT *
  FROM relacional.actividad"
)
YIELD row
CREATE (:Actividad{
 id: row.id_actividad,
 nombre: row.nombre,
 descripcion: row.descripcion,
 fecha_ini: toString(row.fecha_ini),
 fecha_fin: toString(row.fecha_fin),
 plazas: row.plazas,
 id_instalacion: row.id_instalacion,
 id_disciplina: row.id_disciplina,
 id_monitor: row.id_monitor
});


// MONITOR

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT *
  FROM relacional.monitor"
)
YIELD row
CREATE (:Monitor{
 id_usuario: row.id_usuario,
 especialidad: row.especialidad,
 titulacion: row.titulacion
});

// DEPORTISTA

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT *
  FROM relacional.deportista"
)
YIELD row
CREATE (:Deportista{
 id_usuario: row.id_usuario,
 elite: row.elite
});

// USUARIO -> CAMPUS

MATCH (u:Usuario)
MATCH (c:Campus {id:u.id_campus})
CREATE (u)-[:PERTENECE_A]->(c);


// INSTALACION -> CAMPUS

MATCH (i:Instalacion)
MATCH (c:Campus {id:i.id_campus})
CREATE (i)-[:PERTENECE_A]->(c);

// ACTIVIDAD -> INSTALACION

MATCH (a:Actividad)
MATCH (i:Instalacion {id:a.id_instalacion})
CREATE (a)-[:SE_REALIZA_EN]->(i);

// ACTIVIDAD -> DISCIPLINA

MATCH (a:Actividad)
MATCH (d:Disciplina {id:a.id_disciplina})
CREATE (a)-[:DE_DISCIPLINA]->(d);

// MATERIAL -> INSTALACION

MATCH (m:Material)
MATCH (i:Instalacion {id:m.id_instalacion})
CREATE (m)-[:UBICADO_EN]->(i);


// DISCIPLINA REFLEXIVA

MATCH (d:Disciplina)
MATCH (padre:Disciplina {id:d.disciplina_padre})
CREATE (d)-[:SUBDISCIPLINA_DE]->(padre);

// INSCRIPCION
CREATE INDEX deportista_usuario IF NOT EXISTS
FOR (d:Deportista)
ON (d.id_usuario);

CREATE INDEX monitor_usuario IF NOT EXISTS
FOR (m:Monitor)
ON (m.id_usuario);

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
  url,
  "
  SELECT id_actividad,
  id_deportista,
  fecha_inscripcion
  FROM relacional.inscripcion
  "
)
YIELD row

MATCH (d:Deportista {id_usuario: row.id_deportista})
MATCH (a:Actividad {id: row.id_actividad})

CREATE (d)-[:INSCRITO_EN {
  fecha_inscripcion: toString(row.fecha_inscripcion)
}]->(a);


// UTILIZA

WITH "jdbc:postgresql://edge-coordinador/edge?user=alumnobd&password=pwalumnobd" AS url
CALL apoc.load.jdbc(
 url,
 "SELECT *
  FROM relacional.utiliza"
)
YIELD row

MATCH (a:Actividad {id: row.id_actividad})
MATCH (m:Material {id: row.id_material})

CREATE (a)-[:UTILIZA {
 cantidad_utilizada: row.cantidad_utilizada
}]->(m);

// MONITOR -> ACTIVIDAD

MATCH (m:Monitor)
MATCH (a:Actividad {id_monitor:m.id_usuario})
CREATE (m)-[:IMPARTE]->(a);

// USUARIO -> MONITOR

MATCH (u:Usuario)
MATCH (m:Monitor {id_usuario:u.id})
CREATE (u)-[:ES_MONITOR]->(m);


// USUARIO -> DEPORTISTA

MATCH (u:Usuario)
MATCH (d:Deportista {id_usuario:u.id})
CREATE (u)-[:ES_DEPORTISTA]->(d);

