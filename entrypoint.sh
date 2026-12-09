#!/bin/bash
set -e

PG_VERSION=16
PG_DATA="/var/lib/postgresql/${PG_VERSION}/main"
PG_CONF="/etc/postgresql/${PG_VERSION}/main"

if [ ! -s "${PG_DATA}/PG_VERSION" ]; then
    mkdir -p "${PG_DATA}"
    chown -R postgres:postgres "${PG_DATA}"
    chmod 700 "${PG_DATA}"

    su - postgres -c "/usr/lib/postgresql/${PG_VERSION}/bin/initdb -D '${PG_DATA}' --encoding=UTF8 --locale=C.UTF-8"

    su - postgres -c "/usr/lib/postgresql/${PG_VERSION}/bin/pg_ctl -D '${PG_DATA}' -o \"-c config_file=${PG_CONF}/postgresql.conf\" -w start"

    su - postgres -c "psql -c \"ALTER USER postgres WITH PASSWORD 'pwalumnobd'\""
    su - postgres -c "psql -c \"CREATE USER alumnobd WITH SUPERUSER CREATEDB CREATEROLE LOGIN PASSWORD 'pwalumnobd'\""
    su - postgres -c "psql -c \"CREATE DATABASE edge WITH OWNER = alumnobd\""
    su - postgres -c "psql -d edge -c 'CREATE EXTENSION IF NOT EXISTS citus;'"
    su - postgres -c "psql -d edge -c 'CREATE EXTENSION IF NOT EXISTS postgis;'"

    su - postgres -c "/usr/lib/postgresql/${PG_VERSION}/bin/pg_ctl -D '${PG_DATA}' -w stop"
fi

exec su - postgres -c "/usr/lib/postgresql/${PG_VERSION}/bin/postgres -D '${PG_DATA}' -c config_file=${PG_CONF}/postgresql.conf"
