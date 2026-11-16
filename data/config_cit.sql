--| #--#--# CONFIGURACIÖN DE LOS WORKERS #--#--# |--
--Añadimos los nodos worker al sistema distribuido
SELECT * from citus_add_node('edge-worker1', 5432);
SELECT * from citus_add_node('edge-worker2', 5432);
SELECT * from citus_add_node('edge-worker3', 5432);


--Tablas de referencia
SELECT create_reference_table('test.Campus');
SELECT create_reference_table('test.Instalacion');
SELECT create_reference_table('test.Usuario');
SELECT create_reference_table('test.Monitor');
SELECT create_reference_table('test.Deportista');
SELECT create_reference_table('test.Disciplina');
SELECT create_reference_table('test.Material');


--Distribución de las tablas grandes
SELECT create_distributed_table('test.Actividad', 'id_actividad');
SELECT create_distributed_table('test.Inscripcion', 'id_actividad', colocate_with => 'test.Actividad');
SELECT create_distributed_table('test.Utiliza', 'id_actividad', colocate_with => 'test.Actividad');


--| #--#--# INSERCIONES DE LOS DATOS #--#--# |--
--1. Campus (Sin dependencias)
INSERT INTO test.Campus (id_campus, nombre, localizacion)
SELECT id_campus, nombre, localizacion FROM relacional.Campus;

--2. Instalacion (Depende de Campus)
INSERT INTO test.Instalacion (id_instalacion, nombre, capacidad, id_campus, localizacion, superficie)
SELECT id_instalacion, nombre, capacidad, id_campus, localizacion, superficie FROM relacional.Instalacion;

--3. Usuario (Depende de Campus)
INSERT INTO test.Usuario (id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus)
SELECT id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus FROM relacional.Usuario;

--4. Monitor (Depende de Usuario)
INSERT INTO test.Monitor (id_usuario, especialidad, titulacion)
SELECT id_usuario, especialidad, titulacion FROM relacional.Monitor;

--5. Deportista (Depende de Usuario)
INSERT INTO test.Deportista (id_usuario, elite)
SELECT id_usuario, elite FROM relacional.Deportista;

--6. Disciplina (Autoreferencia opcional, se inserta completa)
INSERT INTO test.Disciplina (id_disciplina, nombre, descripcion, disciplina_padre)
SELECT id_disciplina, nombre, descripcion, disciplina_padre FROM relacional.Disciplina;

--7. Actividad (Depende de Instalacion, Disciplina y Monitor)
INSERT INTO test.Actividad (id_actividad, nombre, descripcion, fecha_ini, fecha_fin, plazas, id_instalacion, id_disciplina, id_monitor)
SELECT id_actividad, nombre, descripcion, fecha_ini, fecha_fin, plazas, id_instalacion, id_disciplina, id_monitor FROM relacional.Actividad;

--8. Material (Depende de Instalacion)
INSERT INTO test.Material (id_material, id_instalacion, nombre, descripcion, cantidad_total, cantidad_disponible)
SELECT id_material, id_instalacion, nombre, descripcion, cantidad_total, cantidad_disponible FROM relacional.Material;

--9. Utiliza (Depende de Actividad y Material)
INSERT INTO test.Utiliza (id_actividad, id_material, cantidad_utilizada)
SELECT id_actividad, id_material, cantidad_utilizada FROM relacional.Utiliza;

--10. Inscripcion (Depende de Actividad y Deportista)
INSERT INTO test.Inscripcion (id_actividad, id_deportista, fecha_inscripcion)
SELECT id_actividad, id_deportista, fecha_inscripcion FROM relacional.Inscripcion;

