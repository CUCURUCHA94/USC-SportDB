#!/bin/bash
set -euo pipefail

wait_for() {
  local descripcion="$1"
  shift

  for _ in $(seq 1 60); do
    if "$@" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done

  echo "No se pudo esperar a ${descripcion}" >&2
  return 1
}

init_replica_set() {
  local host="$1"
  local replica_set="$2"
  local configsvr="$3"
  local miembros="$4"
  local opcion_configsvr=""

  if [[ "$configsvr" == "true" ]]; then
    opcion_configsvr="configsvr:true,"
  fi

  mongosh --host "$host" --port 27017 --quiet --eval "
    try {
      const estado = rs.status();
      if (estado.ok !== 1) {
        rs.initiate({
          _id: '${replica_set}',
          ${opcion_configsvr}
          members: ${miembros}
        });
      }
    } catch (error) {
      rs.initiate({
        _id: '${replica_set}',
        ${opcion_configsvr}
        members: ${miembros}
      });
    }
  "
}

wait_primary() {
  local descripcion="$1"
  local host="$2"

  wait_for "$descripcion" mongosh --host "$host" --port 27017 --quiet --eval '
    const estado = rs.status();
    if (
      estado.ok !== 1 ||
      !estado.members.some(miembro => miembro.stateStr === "PRIMARY")
    ) {
      quit(1);
    }
  '
}

for host in \
  m1-conf m2-conf m3-conf \
  m1-shard1 m2-shard1 m3-shard1 \
  m1-shard2 m2-shard2 m3-shard2 \
  m1-shard3 m2-shard3 m3-shard3
do
  wait_for "MongoDB $host" mongosh --host "$host" --port 27017 --quiet --eval \
    'db.adminCommand({ping: 1})'
done

init_replica_set \
  m1-conf rsConfServer true \
  '[{_id:0,host:"m1-conf:27017"},{_id:1,host:"m2-conf:27017"},{_id:2,host:"m3-conf:27017"}]'
wait_primary "rsConfServer" m1-conf

init_replica_set \
  m1-shard1 rsShard1 false \
  '[{_id:0,host:"m1-shard1:27017"},{_id:1,host:"m2-shard1:27017"},{_id:2,host:"m3-shard1:27017"}]'
wait_primary "rsShard1" m1-shard1

init_replica_set \
  m1-shard2 rsShard2 false \
  '[{_id:0,host:"m1-shard2:27017"},{_id:1,host:"m2-shard2:27017"},{_id:2,host:"m3-shard2:27017"}]'
wait_primary "rsShard2" m1-shard2

init_replica_set \
  m1-shard3 rsShard3 false \
  '[{_id:0,host:"m1-shard3:27017"},{_id:1,host:"m2-shard3:27017"},{_id:2,host:"m3-shard3:27017"}]'
wait_primary "rsShard3" m1-shard3

for router in m1-router m2-router m3-router; do
  wait_for "router $router" mongosh --host "$router" --port 27017 --quiet --eval \
    'db.adminCommand({ping: 1})'
done

mongosh --host m1-router --port 27017 --quiet --eval '
  const admin = db.getSiblingDB("admin");
  const existentes = new Set(
    admin.runCommand({listShards: 1}).shards.map(shard => shard._id)
  );

  const shards = [
    ["rsShard1", "rsShard1/m1-shard1:27017,m2-shard1:27017,m3-shard1:27017"],
    ["rsShard2", "rsShard2/m1-shard2:27017,m2-shard2:27017,m3-shard2:27017"],
    ["rsShard3", "rsShard3/m1-shard3:27017,m2-shard3:27017,m3-shard3:27017"]
  ];

  for (const [nombre, conexion] of shards) {
    if (!existentes.has(nombre)) {
      const resultado = admin.runCommand({addShard: conexion});
      if (resultado.ok !== 1) {
        throw new Error(`No se pudo añadir ${nombre}: ${tojson(resultado)}`);
      }
    }
  }
'

importar_si_vacia() {
  local coleccion="$1"
  local fichero="$2"
  local cantidad

  cantidad="$(
    mongosh --host m1-router --port 27017 --quiet --eval \
      "print(db.getSiblingDB('sportdb').${coleccion}.countDocuments())"
  )"

  if [[ "$cantidad" == "0" ]]; then
    mongoimport \
      --host m1-router \
      --port 27017 \
      --db sportdb \
      --collection "$coleccion" \
      --file "$fichero" \
      --drop \
      --quiet
  fi
}

importar_si_vacia actividades /data/mongodb/actividades.json
importar_si_vacia instalaciones /data/mongodb/instalaciones.json
importar_si_vacia usuarios /data/mongodb/usuarios.json

estado_sharding="$(
  mongosh --host m1-router --port 27017 --quiet --eval \
    "print(db.getSiblingDB('config').collections.findOne({_id:'sportdb.actividades'}) ? 'sharded' : 'pending')"
)"

if [[ "$estado_sharding" != "sharded" ]]; then
  mongosh \
    --host m1-router \
    --port 27017 \
    --db sportdb \
    --file /scripts/sharding.js
fi

mongosh \
  --host m1-router \
  --port 27017 \
  --db sportdb \
  --file /scripts/setup.js

mongosh \
  --host m1-router \
  --port 27017 \
  --db sportdb \
  --file /scripts/indices.js

echo "MongoDB inicializado correctamente"
