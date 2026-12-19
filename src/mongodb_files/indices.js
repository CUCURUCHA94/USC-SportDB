db.actividades.getIndexes()

db.instalaciones.getIndexes()

db.usuarios.getIndexes()

db.disciplinas.getIndexes()

db.actividades.createIndex(
  {id_actividad: 1},
  {name: "idx_actividad_id"}
)

db.actividades.createIndex(
  {"disciplina.id_disciplina": 1},
  {name: "idx_actividad_disciplina"}
)

db.instalaciones.createIndex(
  {id_instalacion: 1},
  {name: "idx_instalacion_id"}
)

db.instalaciones.createIndex(
  {"materiales.id_material": 1},
  {name: "idx_instalacion_material"}
)

db.usuarios.createIndex(
  {id_usuario: 1},
  {name: "idx_usuario_id"}
)

db.usuarios.createIndex(
  {"deportista.elite": 1},
  {name: "idx_usuario_elite"}
)

db.disciplinas.createIndex(
  {id_disciplina: 1},
  {name: "idx_disciplina_id"}
)

db.disciplinas.createIndex(
  {disciplina_padre: 1},
  {name: "idx_disciplina_padre"}
)
