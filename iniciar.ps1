#!/bin/bash
Write-Output '1. Levantando el cluster en Docker'
docker compose up -d --build

Write-Output '2. Esperando 1 minuto a que PostgreSQL inicie'
Start-Sleep 60

Write-Output '3. Ejecutando el main.py'
python src/main.py

Write-Output '4. Pruebas correctas, apagando cluster'
docker compose down

Write-Output '5. Revisa el CSV con los resultados en /consultas'