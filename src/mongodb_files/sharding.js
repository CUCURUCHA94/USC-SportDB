sh.enableSharding("sportdb")

db.actividades.createIndex(
  {id_actividad: "hashed"},
  {name: "idx_actividad_hashed"}
)

db.usuarios.createIndex(
  {id_usuario: "hashed"},
  {name: "idx_usuario_hashed"}
)

sh.shardCollection(
  "sportdb.actividades",
  {id_actividad: "hashed"}
)

sh.shardCollection(
  "sportdb.usuarios",
  {id_usuario: "hashed"}
)
