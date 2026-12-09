--| #--#--# CONFIGURACIÖN DE LOS WORKERS #--#--# |--
CREATE EXTENSION IF NOT EXISTS citus;
-- Espera a que los workers estén listos antes de añadirlos
SELECT pg_sleep(20);
--Añadimos los nodos worker al sistema distribuido
SELECT * from citus_add_node('edge-worker1', 5432);
SELECT * from citus_add_node('edge-worker2', 5432);
SELECT * from citus_add_node('edge-worker3', 5432);
-- SELECT * from citus_add_node('edge-gria-citus-worker1', 5432)
-- SELECT * from citus_add_node('edge-gria-citus-worker2', 5432)
-- SELECT * from citus_add_node('edge-gria-citus-worker3', 5432)


--Tablas de referencia
SELECT create_reference_table('distribuido.Campus');
SELECT create_reference_table('distribuido.Instalacion');
SELECT create_reference_table('distribuido.Usuario');
SELECT create_reference_table('distribuido.Monitor');
SELECT create_reference_table('distribuido.Deportista');
SELECT create_reference_table('distribuido.Disciplina');
SELECT create_reference_table('distribuido.Material');


--Distribución de las tablas grandes
SELECT create_distributed_table('distribuido.Actividad', 'id_actividad');
SELECT create_distributed_table('distribuido.Inscripcion', 'id_actividad', colocate_with => 'distribuido.Actividad');
SELECT create_distributed_table('distribuido.Utiliza', 'id_actividad', colocate_with => 'distribuido.Actividad');


--| #--#--# INSERCIONES DE LOS DATOS #--#--# |--
--1. Campus (Sin dependencias)
INSERT INTO distribuido.Campus (id_campus, nombre, localizacion, ubicacion)
SELECT id_campus, nombre, localizacion, ubicacion FROM relacional.Campus;

--2. Instalacion (Depende de Campus)
INSERT INTO distribuido.Instalacion (id_instalacion, nombre, capacidad, id_campus, localizacion, superficie, ubicacion)
SELECT id_instalacion, nombre, capacidad, id_campus, localizacion, superficie, ubicacion FROM relacional.Instalacion;

--3. Usuario (Depende de Campus)
INSERT INTO distribuido.Usuario (id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus, ubicacion)
SELECT id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus, ubicacion FROM relacional.Usuario;

--4. Monitor (Depende de Usuario)
INSERT INTO distribuido.Monitor (id_usuario, especialidad, titulacion)
SELECT id_usuario, especialidad, titulacion FROM relacional.Monitor;

--5. Deportista (Depende de Usuario)
INSERT INTO distribuido.Deportista (id_usuario, elite)
SELECT id_usuario, elite FROM relacional.Deportista;

--6. Disciplina (Autoreferencia opcional, se inserta completa)
INSERT INTO distribuido.Disciplina (id_disciplina, nombre, descripcion, disciplina_padre)
SELECT id_disciplina, nombre, descripcion, disciplina_padre FROM relacional.Disciplina;

--7. Actividad (Depende de Instalacion, Disciplina y Monitor)
INSERT INTO distribuido.Actividad (id_actividad, nombre, descripcion, fecha_ini, fecha_fin, plazas, id_instalacion, id_disciplina, id_monitor)
SELECT id_actividad, nombre, descripcion, fecha_ini, fecha_fin, plazas, id_instalacion, id_disciplina, id_monitor FROM relacional.Actividad;

--8. Material (Depende de Instalacion)
INSERT INTO distribuido.Material (id_material, id_instalacion, nombre, descripcion, cantidad_total, cantidad_disponible)
SELECT id_material, id_instalacion, nombre, descripcion, cantidad_total, cantidad_disponible FROM relacional.Material;

--9. Utiliza (Depende de Actividad y Material)
INSERT INTO distribuido.Utiliza (id_actividad, id_material, cantidad_utilizada)
SELECT id_actividad, id_material, cantidad_utilizada FROM relacional.Utiliza;

--10. Inscripcion (Depende de Actividad y Deportista)
INSERT INTO distribuido.Inscripcion (id_actividad, id_deportista, fecha_inscripcion)
SELECT id_actividad, id_deportista, fecha_inscripcion FROM relacional.Inscripcion;

-- Copia local de disciplinas
DROP TABLE IF EXISTS tmp_disciplina;
CREATE TABLE tmp_disciplina AS
SELECT id_disciplina, nombre, disciplina_padre
FROM distribuido.disciplina;

-- Copia local de actividades
DROP TABLE IF EXISTS tmp_actividad;
CREATE TABLE tmp_actividad AS
SELECT id_actividad, id_disciplina
FROM distribuido.actividad;

-- Relaciones entre disciplinas y sus ascendentes
DROP TABLE IF EXISTS tmp_ascendente;
CREATE TABLE tmp_ascendente AS
WITH RECURSIVE ascendentes AS (
    -- CASO BASE: cada disciplina es ascendente de sí misma
    SELECT d.id_disciplina AS id_disciplina_origen, d.id_disciplina, d.nombre, d.disciplina_padre,
        ARRAY[d.id_disciplina] AS ids
    FROM tmp_disciplina d
    UNION ALL
    -- CASO REC: recorrer la jerarquía hasta la raíz
    SELECT j.id_disciplina_origen, padre.id_disciplina, padre.nombre, padre.disciplina_padre,
        array_append(j.ids, padre.id_disciplina)
    FROM tmp_disciplina padre
        JOIN ascendentes j ON padre.id_disciplina = j.disciplina_padre
    WHERE NOT padre.id_disciplina = ANY(j.ids)
)
SELECT id_disciplina_origen, id_disciplina AS id_disciplina_ascendente, nombre
FROM ascendentes;

ANALYZE distribuido.usuario;
ANALYZE distribuido.instalacion;
ANALYZE distribuido.campus;
ANALYZE distribuido.actividad;
ANALYZE distribuido.disciplina;