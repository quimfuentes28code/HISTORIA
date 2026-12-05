# Mide el rendimiento del juego sin abrir el editor: arranca HISTORIA en modo juego (ventana 1920x1080),
# sin ventana visible (-RenderOffScreen), espera, apunta la memoria de la tarjeta grafica (nvidia-smi) y los fps (CsvProfiler) y lo cierra.
# Resultado en Saved/Historia/rendimiento.txt
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/MedirRendimiento.ps1 [-Segundos 120] [-Fotogramas 3000]

param(
    [int]$Segundos = 120,
    [int]$Fotogramas = 3000,
    [string]$Extra = ''
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz
. "$PSScriptRoot/Comun.ps1"

$ue = Get-RutaUnreal
if (-not $ue) { throw "No se encuentra Unreal Engine" }
$editor = Join-Path $ue "Engine/Binaries/Win64/UnrealEditor.exe"
$proyecto = Join-Path $Raiz "HISTORIA.uproject"
$csvDir = Join-Path $Raiz "Saved/Profiling/CSV"
$antes = @(Get-ChildItem $csvDir -Filter *.csv -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })

# Graba un numero fijo de fotogramas y guarda el archivo al acabar (si se cierra el juego antes, el archivo
# queda a medias y solo tiene los primeros segundos de carga)
$cmds = "CsvProfile Frames=$Fotogramas"
$argumentos = @("`"$proyecto`"", "-game", "-windowed", "-ResX=1920", "-ResY=1080", "-nosplash", "-unattended", "-RenderOffScreen",
                "-ExecCmds=`"$cmds`"") + ($Extra -split ' ' | Where-Object { $_ })
$p = Start-Process -FilePath $editor -ArgumentList $argumentos -PassThru
$maximo = 0
$lineas = @()
for ($t = 0; $t -lt $Segundos; $t += 5) {
    Start-Sleep 5
    if ($p.HasExited) { break }
    $mb = [int]((& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits) -split "`n")[0]
    if ($mb -gt $maximo) { $maximo = $mb }
    $lineas += "t=$t s  memoria grafica usada: $mb MB"
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
Start-Sleep 3

$res = @("Memoria grafica maxima: $maximo MB (incluye Windows y otros programas)") + $lineas
$nuevo = Get-ChildItem $csvDir -Filter *.csv -ErrorAction SilentlyContinue | Where-Object { $antes -notcontains $_.FullName } |
    Sort-Object LastWriteTime | Select-Object -Last 1
if ($nuevo) { $res = @(& python Tools/analizar_csv.py $nuevo.FullName) + $res }
else { $res = @("(sin datos de fps: el juego se cerro antes o no grabo el CSV)") + $res }
New-Item -ItemType Directory -Force "Saved/Historia" | Out-Null
$res | Out-File -Encoding utf8 "Saved/Historia/rendimiento.txt"
$res | Select-Object -First 40
