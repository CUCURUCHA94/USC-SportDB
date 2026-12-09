Write-Output '1. Levantando el cluster en Docker'
$inicio = Get-Date
docker compose up -d --build

Write-Output '2. Esperando 1 minuto a que PostgreSQL inicie'
Start-Sleep 60

Write-Output '3. Ejecutando el main.py'
py src/main.py

Write-Output '4. Pruebas correctas, apagando cluster'
docker compose down

$fin = Get-Date
$duracion = ($fin - $inicio).TotalSeconds
Write-Output "Tiempo total de ejecucion: $duracion segundos"

Write-Output '5. Revisa el CSV con los resultados en /consultas'