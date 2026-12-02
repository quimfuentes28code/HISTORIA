<#
  Compila el codigo C++ del proyecto (objetivo HISTORIAEditor, Win64, Development).
  Uso:  powershell -ExecutionPolicy Bypass -File Tools\Compilar.ps1
  Codigos de salida: 0 = bien, 1 = error de compilacion, 2 = falta Unreal, 3 = el editor esta abierto.
#>
param(
    [ValidateSet('Development', 'DebugGame')]
    [string]$Configuracion = 'Development',
    [switch]$IgnorarEditorAbierto
)

. "$PSScriptRoot\Comun.ps1"

$ue = Get-RutaUnreal
if (-not $ue) { Write-Error2 "No encuentro Unreal Engine $VersionUnreal. Instalalo desde el Epic Games Launcher."; exit 2 }

if (-not $IgnorarEditorAbierto -and (Test-EditorAbierto)) {
    Write-Error2 'El editor de Unreal esta abierto. Cierralo antes de compilar (o usa Live Coding con Ctrl+Alt+F11 si solo cambia el interior de funciones).'
    exit 3
}

$build = Join-Path $ue 'Engine\Build\BatchFiles\Build.bat'
Write-Paso "Compilando HISTORIAEditor ($Configuracion) con $ue"
& $build HISTORIAEditor Win64 $Configuracion "-Project=$Uproject" -WaitMutex -NoHotReloadFromIDE
$codigo = $LASTEXITCODE
if ($codigo -eq 0) { Write-Ok 'Compilacion terminada sin errores.' } else { Write-Error2 "La compilacion ha fallado (codigo $codigo)." ; exit 1 }
exit 0
