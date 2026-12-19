db.actividades.aggregate([
  {
    $group: {
      _id: "$disciplina.id_disciplina",
      nombre: { $first: "$disciplina.nombre" },
      disciplina_padre: { $first: "$disciplina.disciplina_padre" }
    }
  },
  {
    $project: {
      _id: 0,
      id_disciplina: "$_id",
      nombre: 1,
      disciplina_padre: 1
    }
  },
  { $out: "disciplinas" }
])
