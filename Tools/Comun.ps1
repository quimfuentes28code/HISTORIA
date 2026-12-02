# Funciones compartidas por los scripts de Tools/. Se carga con:  . "$PSScriptRoot\Comun.ps1"
# (Sin acentos a proposito: Windows PowerShell 5.1 lee mal los .ps1 UTF-8 sin BOM.)

$Script:VersionUnreal = '5.8'
$Script:RaizProyecto  = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Script:Uproject      = Join-Path $Script:RaizProyecto 'HISTORIA.uproject'

function Get-RutaUnreal {
    <# Devuelve la carpeta de instalacion de Unreal 5.8 (la que contiene Engine\), o $null. #>
    if ($env:UE_ROOT -and (Test-Path (Join-Path $env:UE_ROOT 'Engine\Binaries\Win64'))) { return $env:UE_ROOT }

    foreach ($clave in @("HKLM:\SOFTWARE\EpicGames\Unreal Engine\$Script:VersionUnreal",
                         "HKLM:\SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\$Script:VersionUnreal")) {
        try {
            $dir = (Get-ItemProperty -Path $clave -ErrorAction Stop).InstalledDirectory
            if ($dir -and (Test-Path (Join-Path $dir 'Engine'))) { return $dir }
        } catch {}
    }

    $dat = Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path $dat) {
        try {
            $lista = (Get-Content $dat -Raw | ConvertFrom-Json).InstallationList
            $ue = $lista | Where-Object { $_.AppName -eq "UE_$Script:VersionUnreal" } | Select-Object -First 1
            if ($ue -and (Test-Path (Join-Path $ue.InstallLocation 'Engine'))) { return $ue.InstallLocation }
        } catch {}
    }

    foreach ($dir in @("$env:ProgramFiles\Epic Games\UE_$Script:VersionUnreal", "C:\Epic Games\UE_$Script:VersionUnreal", "D:\Epic Games\UE_$Script:VersionUnreal")) {
        if (Test-Path (Join-Path $dir 'Engine')) { return $dir }
    }
    return $null
}

function Test-EditorAbierto {
    <# True si hay un Unreal Editor abierto con este proyecto. #>
    $procesos = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" -ErrorAction SilentlyContinue
    foreach ($p in $procesos) {
        if ($p.CommandLine -and $p.CommandLine -match 'HISTORIA\.uproject') { return $true }
    }
    # Si no sabemos la linea de comandos, cualquier UnrealEditor cuenta como abierto.
    return [bool]($procesos | Where-Object { -not $_.CommandLine })
}

function Write-Paso([string]$texto) { Write-Host "==> $texto" -ForegroundColor Cyan }
function Write-Ok([string]$texto)   { Write-Host "[OK]    $texto" -ForegroundColor Green }
function Write-Falta([string]$texto){ Write-Host "[FALTA] $texto" -ForegroundColor Yellow }
function Write-Error2([string]$texto){ Write-Host "[ERROR] $texto" -ForegroundColor Red }
