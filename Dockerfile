FROM ubuntu:jammy

EXPOSE 5432

ARG DEBIAN_FRONTEND=noninteractive

RUN apt-get update && \
    apt-get install -y curl gnupg lsb-release && \
    curl -fsSL https://install.citusdata.com/community/deb.sh | bash && \
    apt-get update && \
    apt-get install -y \
        postgresql-16 \
        postgresql-16-citus-12.1 \
        postgresql-16-postgis-3 && \
    rm -rf /var/lib/apt/lists/*

COPY pg_hba.conf /etc/postgresql/16/main/
COPY entrypoint.sh /entrypoint.sh

RUN sed -i 's/\r$//' /entrypoint.sh && \
    chmod +x /entrypoint.sh && \
    pg_conftool 16 main set shared_preload_libraries citus && \
    pg_conftool 16 main set listen_addresses '*' && \
    pg_conftool 16 main set wal_level 'logical' && \
    rm -rf /var/lib/postgresql/16/main/*

RUN useradd -rm -d /home/alumnobd -s /bin/bash -g root -G sudo -p "$(openssl passwd -6 pwalumnobd)" alumnobd

ENTRYPOINT ["/entrypoint.sh"]
