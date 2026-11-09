--| #--#--# CONFIGURACIÖN DE LOS WORKERS #--#--# |--
--Añadimos los nodos worker al sistema distribuido
SELECT * from citus_add_node('edge-worker1', 5432);
SELECT * from citus_add_node('edge-worker2', 5432);
SELECT * from citus_add_node('edge-worker3', 5432);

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
INSERT INTO distribuido.Campus (id_campus, nombre, localizacion)
SELECT id_campus, nombre, localizacion FROM relacional.Campus;

--2. Instalacion (Depende de Campus)
INSERT INTO distribuido.Instalacion (id_instalacion, nombre, capacidad, id_campus, localizacion, superficie)
SELECT id_instalacion, nombre, capacidad, id_campus, localizacion, superficie FROM relacional.Instalacion;

--3. Usuario (Depende de Campus)
INSERT INTO distribuido.Usuario (id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus)
SELECT id_usuario, nombre, apellidos, correo, dir_calle, dir_numero, dir_piso, id_campus FROM relacional.Usuario;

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
