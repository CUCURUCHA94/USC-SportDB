FROM ubuntu:jammy
EXPOSE 5432
ARG DEBIAN_FRONTEND=noninteractive
RUN apt update && \
    apt install -y curl && \
    curl https://install.citusdata.com/community/deb.sh | bash && \
    apt update && \
    apt install -y postgresql-16 && \
    apt install -y postgresql-16-citus-12.1 && \
    apt install -y postgresql-16-postgis-3 && \
    apt install -y postgresql-16-columnar

COPY pg_hba.conf /etc/postgresql/16/main/

RUN pg_conftool 16 main set shared_preload_libraries citus
RUN pg_conftool 16 main set listen_addresses '*'
RUN pg_conftool 16 main set wal_level 'logical'


# 3. Crear usuarios, contraseñas y base de datos (como en tu práctica 1)
RUN useradd -rm -d /home/alumnobd -s /bin/bash -g root -G sudo -p pwalumnobd alumnobd

RUN service postgresql start && \
    su postgres -c "psql -c \"ALTER USER postgres WITH PASSWORD 'pwalumnobd'\"" &&\
    su postgres -c "psql -c \"CREATE USER alumnobd WITH superuser createdb createrole login password 'pwalumnobd'\"" &&\
    su postgres -c "psql -c \"CREATE DATABASE edge WITH owner = alumnobd\"" &&\
    su postgres -c "psql -c 'CREATE EXTENSION citus;'"

CMD service postgresql start && tail -f /dev/null
