<#
  Comprueba que el PC tiene todo lo necesario para desarrollar HISTORIA y, si se pide, instala lo que falte.

  Uso:
    powershell -ExecutionPolicy Bypass -File Tools\ComprobarPC.ps1            -> informe completo
    powershell -ExecutionPolicy Bypass -File Tools\ComprobarPC.ps1 -Hook      -> resumen corto (lo usa Claude al empezar)
    powershell -ExecutionPolicy Bypass -File Tools\ComprobarPC.ps1 -Instalar Git,GitHubCLI,VisualStudio,EpicLauncher,NodeJS,MeshyCLI
    powershell -ExecutionPolicy Bypass -File Tools\ComprobarPC.ps1 -ConfigurarRepo   -> ajustes de Git de este repositorio
#>
param(
    [switch]$Hook,
    [string[]]$Instalar = @(),
    [switch]$ConfigurarRepo
)

$ErrorActionPreference = 'Continue'
. "$PSScriptRoot\Comun.ps1"

function Test-Comando([string]$nombre) { return [bool](Get-Command $nombre -ErrorAction SilentlyContinue) }

function Update-RutaSesion {
    # Recarga el PATH tras instalar algo, sin cerrar la terminal.
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Get-VisualStudio {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (-not (Test-Path $vswhere)) { return $null }
    $info = & $vswhere -products * -requires Microsoft.VisualStudio.Workload.NativeGame Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -format json | ConvertFrom-Json
    return ($info | Sort-Object installationVersion -Descending | Select-Object -First 1)
}

function Get-VersionNode {
    if (-not (Test-Comando 'node')) { return $null }
    try { return [version]((node --version).TrimStart('v')) } catch { return $null }
}

# --------------------------------------------------------------------------------------------
# Instalacion (solo cuando se pide con -Instalar)
# --------------------------------------------------------------------------------------------
$paquetes = @{
    'Git'          = @{ Id = 'Git.Git'; Extra = @() }
    'GitHubCLI'    = @{ Id = 'GitHub.cli'; Extra = @() }
    'EpicLauncher' = @{ Id = 'EpicGames.EpicGamesLauncher'; Extra = @() }
    'NodeJS'       = @{ Id = 'OpenJS.NodeJS.LTS'; Extra = @() }
    'VisualStudio' = @{ Id = 'Microsoft.VisualStudio.2022.Community'; Extra = @('--override',
        '--passive --wait --norestart --add Microsoft.VisualStudio.Workload.NativeGame --add Microsoft.VisualStudio.Workload.NativeDesktop --add Microsoft.VisualStudio.Component.VC.Tools.x86.x64 --add Microsoft.VisualStudio.Component.Windows11SDK.22621 --includeRecommended') }
}

if ($Instalar.Count -gt 0) {
    if (-not (Test-Comando 'winget')) {
        Write-Error2 'No esta "winget" (Instalador de aplicaciones de Microsoft Store). Actualiza "App Installer" desde Microsoft Store.'
        exit 2
    }
    foreach ($nombre in $Instalar) {
        if ($nombre -eq 'MeshyCLI') {
            Update-RutaSesion
            if (-not (Test-Comando 'npm')) { Write-Error2 'Para Meshy hace falta Node.js primero (-Instalar NodeJS).'; continue }
            Write-Paso 'Instalando Meshy CLI (npm install -g meshy-cli@0.8)'
            npm install -g meshy-cli@0.8
            continue
        }
        if (-not $paquetes.ContainsKey($nombre)) { Write-Error2 "No se instalar '$nombre'."; continue }
        $p = $paquetes[$nombre]
        Write-Paso "Instalando $nombre ($($p.Id)) con winget. Windows puede pedir permiso de administrador."
        if ($nombre -eq 'VisualStudio') { Write-Host '     Visual Studio ocupa unos 20-30 GB y tarda un buen rato. Es normal.' }
        $argumentos = @('install', '--id', $p.Id, '-e', '--source', 'winget', '--accept-package-agreements', '--accept-source-agreements') + $p.Extra
        & winget @argumentos
        if ($LASTEXITCODE -eq 0) { Write-Ok "$nombre instalado." } else { Write-Error2 "winget devolvio el codigo $LASTEXITCODE al instalar $nombre." }
    }
    Update-RutaSesion
    if ($Instalar -contains 'Git') { git lfs install | Out-Null }
}

if ($ConfigurarRepo) {
    Push-Location $RaizProyecto
    git lfs install | Out-Null
    # Los archivos "lockable" quedan editables aunque no esten bloqueados: Unreal no da errores de "solo lectura".
    # Claude comprueba los bloqueos antes de tocar o subir nada.
    git config lfs.setlockablereadonly false
    git config pull.rebase false
    git config core.autocrlf true
    git config lfs.locksverify true
    Pop-Location
    Write-Ok 'Repositorio configurado (LFS, bloqueos sin solo-lectura, pull con merge).'
}

# --------------------------------------------------------------------------------------------
# Comprobacion
# --------------------------------------------------------------------------------------------
$resultados = New-Object System.Collections.Generic.List[object]
function Add-Resultado($nombre, $ok, $detalle, $arreglo) {
    $resultados.Add([pscustomobject]@{ Nombre = $nombre; Ok = $ok; Detalle = $detalle; Arreglo = $arreglo })
}

$so = (Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue)
Add-Resultado 'Windows' $true ("$($so.Caption) $($so.Version)") ''

Add-Resultado 'winget' (Test-Comando 'winget') 'Instalador de aplicaciones' 'Actualizar "App Installer" en Microsoft Store'

$gitOk = Test-Comando 'git'
Add-Resultado 'Git' $gitOk ($(if ($gitOk) { (git --version) } else { 'no instalado' })) '-Instalar Git'

$lfsOk = $false
if ($gitOk) { $lfsOk = [bool](git lfs version 2>$null) }
Add-Resultado 'Git LFS' $lfsOk ($(if ($lfsOk) { (git lfs version) } else { 'no instalado' })) '-Instalar Git (incluye LFS)'

$ghOk = Test-Comando 'gh'
Add-Resultado 'GitHub CLI' $ghOk ($(if ($ghOk) { ((gh --version) | Select-Object -First 1) } else { 'no instalado' })) '-Instalar GitHubCLI'

if ($ghOk) {
    gh auth status --hostname github.com *> $null
    $ghLogin = ($LASTEXITCODE -eq 0)
    $usuario = ''
    if ($ghLogin) { $usuario = (gh api user --jq .login 2>$null) }
    Add-Resultado 'Sesion de GitHub' $ghLogin ($(if ($ghLogin) { "conectado como $usuario" } else { 'sin iniciar sesion' })) 'El usuario escribe en Claude:  ! gh auth login --web -h github.com -p https'
}

$vs = Get-VisualStudio
Add-Resultado 'Visual Studio (C++ juegos)' ([bool]$vs) ($(if ($vs) { "$($vs.displayName) $($vs.installationVersion)" } else { 'falta Visual Studio con "Desarrollo de juegos con C++"' })) '-Instalar VisualStudio'

$ue = Get-RutaUnreal
Add-Resultado "Unreal Engine $VersionUnreal" ([bool]$ue) ($(if ($ue) { $ue } else { 'no encontrado' })) 'Epic Games Launcher > Unreal Engine > Biblioteca > + > 5.8 > Instalar (si falta el launcher: -Instalar EpicLauncher)'

$node = Get-VersionNode
$nodeOk = $node -and ($node -ge [version]'22.12.0')
Add-Resultado 'Node.js >= 22.12 (para Meshy)' $nodeOk ($(if ($node) { "v$node" } else { 'no instalado' })) '-Instalar NodeJS'

$meshyOk = Test-Comando 'meshy'
Add-Resultado 'Meshy CLI (opcional)' $meshyOk ($(if ($meshyOk) { 'instalado' } else { 'no instalado' })) '-Instalar MeshyCLI   y luego:  ! meshy auth login'

if ($gitOk) {
    Push-Location $RaizProyecto
    $nombreGit = git config user.name
    $correoGit = git config user.email
    Add-Resultado 'Identidad de Git' ([bool]($nombreGit -and $correoGit)) ("$nombreGit <$correoGit>") 'git config --global user.name "Nombre"  y  git config --global user.email "correo"'
    $soloLectura = git config lfs.setlockablereadonly
    Add-Resultado 'Ajustes Git del repo' ($soloLectura -eq 'false') ($(if ($soloLectura -eq 'false') { 'configurado' } else { 'sin configurar' })) '-ConfigurarRepo'
    Pop-Location
}

$faltan = @($resultados | Where-Object { -not $_.Ok -and $_.Nombre -notlike '*opcional*' })

# Assets de Fab (no estan en Git: cada uno los anade una vez en su PC). Lista en Tools/assets_fab.json
$fabFaltan = New-Object System.Collections.Generic.List[object]
$fabSinOrganizar = New-Object System.Collections.Generic.List[object]
$listaFab = Join-Path $PSScriptRoot 'assets_fab.json'
if (Test-Path $listaFab) {
    $fab = (Get-Content $listaFab -Raw -Encoding UTF8 | ConvertFrom-Json).assets
    foreach ($a in $fab) {
        $esta = Test-Path (Join-Path $RaizProyecto $a.carpeta)
        $enRaiz = $a.carpeta_fab -and (Test-Path (Join-Path $RaizProyecto $a.carpeta_fab))
        if ($enRaiz) { $fabSinOrganizar.Add($a) }
        elseif (-not $esta -and $a.obligatorio) { $fabFaltan.Add($a) }
    }
}

if ($Hook) {
    # Resumen breve que Claude recibe al empezar la sesion.
    if ($faltan.Count -eq 0) {
        Write-Output "Comprobacion del PC (HISTORIA): todo lo necesario esta instalado. Unreal en: $ue"
    } else {
        Write-Output 'Comprobacion del PC (HISTORIA): FALTAN herramientas. Explicaselo al usuario en espanol sencillo y ofrece instalarlas con la skill /preparar-pc:'
        foreach ($r in $faltan) { Write-Output (" - {0}: {1}. Arreglo: {2}" -f $r.Nombre, $r.Detalle, $r.Arreglo) }
    }
    if ($fabFaltan.Count -gt 0) {
        Write-Output 'FALTAN assets de Fab en este PC (no se suben a GitHub; se anaden una sola vez). Pidele al usuario que abra cada enlace, pulse "Add to project" y elija HISTORIA (con el editor cerrado o abierto), y luego ejecuta Scripts/Python/organizar_fab.py:'
        foreach ($a in $fabFaltan) { Write-Output (" - {0}: {1}" -f $a.nombre, $a.enlace) }
    }
    # Arboles de Poly Haven del Gran Continente (1 GB, no estan en Git)
    $faltaGC = -not (Test-Path (Join-Path $RaizProyecto 'Content/Assets/PolyHaven/fir_tree_01')) -or -not (Test-Path (Join-Path $RaizProyecto 'Content/Assets/PolyHaven/rock_09')) -or -not (Test-Path (Join-Path $RaizProyecto 'Content/Assets/PolyHaven/Suelos'))
    if ((Test-Path (Join-Path $RaizProyecto 'Content/GranContinente')) -and $faltaGC) {
        Write-Output 'FALTAN los modelos de arboles, rocas o texturas del suelo del Gran Continente en este PC (no estan en Git). Con el editor cerrado: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararArboles.ps1 (descarga, importa y planta los arboles; unos 30-40 min).'
    }
    # Arboles plantados (actores ArbolesCelda): no van en Git, cada PC los planta. Tools/arboles_locales.py deja una marca.
    $exclude = Join-Path $RaizProyecto '.git/info/exclude'
    $hayArboles = (Test-Path $exclude) -and (Select-String -Path $exclude -SimpleMatch 'HISTORIA: arboles plantados' -Quiet)
    if ((Test-Path (Join-Path $RaizProyecto 'Content/GranContinente')) -and -not $faltaGC -and -not $hayArboles) {
        Write-Output 'FALTAN los arboles plantados del Gran Continente en este PC (no van en Git: cada PC los planta y salen iguales). Avisa al usuario de que cierre el editor y ejecuta: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararArboles.ps1 (planta los arboles, unos 15-20 min).'
    }
    # Ciudades hechas con packs de Fab: no van en Git, cada PC las construye
    if ((Test-Path (Join-Path $RaizProyecto 'Content/Asian_Village')) -and -not (Test-Path (Join-Path $RaizProyecto 'Content/Ciudades/Pagoda/SM_PagodaTerrazas.uasset'))) {
        Write-Output 'FALTA construir la Ciudad de la pagoda en este PC (no va en Git: cada PC la construye y sale igual). Con el editor cerrado: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararCiudades.ps1 (unos 10 min).'
    }
    if ($fabSinOrganizar.Count -gt 0) {
        Write-Output ('Assets de Fab recien anadidos sin organizar ({0}): ejecuta Tools/EjecutarPython.ps1 -Script Scripts/Python/organizar_fab.py' -f (($fabSinOrganizar | ForEach-Object { $_.nombre }) -join ', '))
    }
    exit 0
}

foreach ($a in $fabFaltan) { Add-Resultado ("Asset de Fab: " + $a.nombre) $false 'no esta en este PC' ("Fab > Add to project > HISTORIA: " + $a.enlace) }
foreach ($a in $fabSinOrganizar) { Add-Resultado ("Asset de Fab: " + $a.nombre) $false 'anadido pero sin organizar' 'Tools\EjecutarPython.ps1 -Script Scripts\Python\organizar_fab.py' }
$faltan = @($resultados | Where-Object { -not $_.Ok -and $_.Nombre -notlike '*opcional*' })

Write-Host ''
Write-Host '=== Comprobacion del PC para HISTORIA ===' -ForegroundColor White
foreach ($r in $resultados) {
    if ($r.Ok) { Write-Ok ("{0}: {1}" -f $r.Nombre, $r.Detalle) }
    else { Write-Falta ("{0}: {1}  ->  {2}" -f $r.Nombre, $r.Detalle, $r.Arreglo) }
}
Write-Host ''
if ($faltan.Count -eq 0) { Write-Ok 'Todo listo para desarrollar.' } else { Write-Falta "Faltan $($faltan.Count) cosas." }
exit 0
