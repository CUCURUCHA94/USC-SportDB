Write-Output '1. Levantando PostgreSQL relacional y MongoDB en Docker'
$inicio = Get-Date
docker compose up -d --build coordinador

$mongoDisponible = Test-NetConnection -ComputerName 127.0.0.1 -Port 27117 -InformationLevel Quiet
if (-not $mongoDisponible) {
    docker compose up -d --build mongo-init
}

Write-Output '2. Esperando 1 minuto a que las bases inicien'
Start-Sleep 60

Write-Output '3. Ejecutando el main.py'
$codigoPython = 0
try {
    $env:MONGO_ONLY = '1'
    py src/main.py
    $codigoPython = $LASTEXITCODE
}
finally {
    Remove-Item Env:MONGO_ONLY
}

Write-Output '4. Apagando cluster'
docker compose down

if ($codigoPython -ne 0) {
    throw "El benchmark finalizó con código $codigoPython"
}

Write-Output 'Pruebas correctas'
$fin = Get-Date
$duracion = ($fin - $inicio).TotalSeconds
Write-Output "Tiempo total de ejecucion: $duracion segundos"

Write-Output '5. Revisa el CSV con los resultados en /consultas'