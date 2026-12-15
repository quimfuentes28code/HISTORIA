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

# --- Add-ons de Fab (Tools/assets_fab.json) ---
function Get-ListaFab {
    return @((Get-Content (Join-Path $PSScriptRoot 'assets_fab.json') -Raw -Encoding UTF8 | ConvertFrom-Json).assets)
}

function Test-AddonFab($a, [switch]$Completo) {
    <# True si el add-on esta en este PC. -Completo mira tambien el tamano, por si una descarga quedo a medias (mas lento). #>
    foreach ($c in @($a.carpeta) + @($a.carpetas_extra | Where-Object { $_ })) {
        $ruta = Join-Path $Script:RaizProyecto $c
        if (-not (Test-Path -LiteralPath $ruta)) { return $false }
        if (-not (Get-ChildItem -LiteralPath $ruta -Recurse -File -Filter *.uasset -ErrorAction SilentlyContinue | Select-Object -First 1)) { return $false }
    }
    if ($Completo -and $a.mb) {
        $mb = (Get-ChildItem -LiteralPath (Join-Path $Script:RaizProyecto $a.carpeta) -Recurse -File | Measure-Object Length -Sum).Sum / 1e6
        if ($mb -lt 0.7 * $a.mb) { return $false }
    }
    return $true
}

# --- Que version de los arboles y de la ciudad hay construida en este PC (no van en Git) ---
$Script:FuentesConstruidas = @{
    # Los planos de los asentamientos quitan arboles (Tools/planos_sin_arboles.py): si cambian, se replantan
    'arboles' = @('Tools/arboles_mapa.py', 'Scripts/Python/colocar_arboles_mapa.py', 'Tools/planos_sin_arboles.py',
        'SourceAssets/Planos/adaptados/plano_E5.json')
    'pagoda'  = @('Tools/ciudad_pagoda_plano.py', 'Scripts/Python/ciudad_pagoda.py', 'Scripts/Python/pagoda_edificios.py',
        'Scripts/Python/pagoda_modelos.py', 'Scripts/Python/pagoda_cerezos.py', 'Tools/pagoda_terreno.py',
        'SourceAssets/Pagoda/medidas_plano.json')
}
function Get-Huella([string]$que) {
    Push-Location $Script:RaizProyecto
    $h = (& git hash-object $Script:FuentesConstruidas[$que]) -join ' '
    Pop-Location
    return $h
}
function Test-Construido([string]$que) {
    $f = Join-Path $Script:RaizProyecto "Saved\Historia\construido_$que.txt"
    return (Test-Path $f) -and ((Get-Content $f -Raw).Trim() -eq (Get-Huella $que))
}
function Set-Construido([string]$que) {
    New-Item -ItemType Directory -Force (Join-Path $Script:RaizProyecto 'Saved\Historia') | Out-Null
    Get-Huella $que | Out-File -Encoding ascii (Join-Path $Script:RaizProyecto "Saved\Historia\construido_$que.txt")
}
