<#
  Empaqueta una version jugable para Windows en Builds\<fecha>\Windows\HISTORIA.exe
  Uso: powershell -ExecutionPolicy Bypass -File Tools\Empaquetar.ps1 [-Configuracion Shipping|Development]
  "Development" deja la consola (tecla de consola) para depurar; "Shipping" es la version final.
#>
param(
    [ValidateSet('Shipping', 'Development')][string]$Configuracion = 'Development'
)

. "$PSScriptRoot\Comun.ps1"

$ue = Get-RutaUnreal
if (-not $ue) { Write-Error2 "No encuentro Unreal Engine $VersionUnreal."; exit 2 }
if (Test-EditorAbierto) { Write-Error2 'Cierra el editor de Unreal antes de empaquetar.'; exit 3 }

$fecha = Get-Date -Format 'yyyy-MM-dd_HHmm'
$destino = Join-Path $RaizProyecto "Builds\$fecha"
$uat = Join-Path $ue 'Engine\Build\BatchFiles\RunUAT.bat'

Write-Paso "Empaquetando ($Configuracion) en $destino. Puede tardar bastante la primera vez."
& $uat BuildCookRun "-project=$Uproject" -noP4 -platform=Win64 "-clientconfig=$Configuracion" `
    -build -cook -stage -pak -iostore -prereqs -archive "-archivedirectory=$destino" -utf8output -unattended
if ($LASTEXITCODE -ne 0) { Write-Error2 "El empaquetado ha fallado (codigo $LASTEXITCODE). Revisa el log de arriba."; exit 1 }

$exe = Get-ChildItem -Path $destino -Filter 'HISTORIA.exe' -Recurse | Select-Object -First 1
Write-Ok "Build lista: $($exe.FullName)"
exit 0
