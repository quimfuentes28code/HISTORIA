# Abre HISTORIA para JUGAR, sin el editor (como lo veria un jugador).
# Dentro del editor, "Play" carga el mapa dos veces (el del editor y el del juego) y la tarjeta
# grafica se queda sin memoria; asi solo se carga el juego.
# Uso: doble clic en "Jugar HISTORIA.cmd" (carpeta del proyecto), o:
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/Jugar.ps1 [-Ventana]

param(
    [switch]$Ventana
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz
. "$PSScriptRoot/Comun.ps1"

$ue = Get-RutaUnreal
if (-not $ue) { throw "No se encuentra Unreal Engine" }
$editor = Join-Path $ue "Engine/Binaries/Win64/UnrealEditor.exe"
$proyecto = Join-Path $Raiz "HISTORIA.uproject"

if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Host "AVISO: el editor de Unreal esta abierto y ocupa mucha memoria de la tarjeta grafica." -ForegroundColor Yellow
    Write-Host "       Para que el juego vaya fluido, guarda y cierra el editor antes de jugar." -ForegroundColor Yellow
}

$argumentos = @("`"$proyecto`"", "-game", "-nosplash")
if ($Ventana) { $argumentos += @("-windowed", "-ResX=1920", "-ResY=1080") } else { $argumentos += "-fullscreen" }
Start-Process -FilePath $editor -ArgumentList $argumentos
Write-Host "Abriendo HISTORIA... (Alt+F4 para salir)"
