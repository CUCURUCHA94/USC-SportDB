#!/bin/bash
set -e

echo '1. Levantando el cluster en Docker'
inicio=$(date +%s)
docker compose up -d --build

echo '2. Esperando 1 minuto a que PostgreSQL inicie'
sleep 60

echo '3. Ejecutando el main.py'
python3 src/main.py

echo '4. Pruebas correctas, apagando cluster'
docker compose down

fin=$(date +%s)
echo "Tiempo total de ejecución: $((fin-inicio)) segundos"

echo '5. Revisa el CSV con los resultados en /consultas'
