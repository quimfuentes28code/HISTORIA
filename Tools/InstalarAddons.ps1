<#
  Instala en este PC todos los add-ons del juego (packs de Fab, flora, cesped, arboles plantados y ciudades).
  Nada de eso va en GitHub: pesa unos 140 GB. La lista esta en Tools/assets_fab.json.

  Sin parametros (o -Estado)      dice que hay, que falta y cuanto espacio hace falta.
  -CopiarDesde E:\HISTORIA_Addons copia los add-ons desde un disco o carpeta de red. Nunca pisa archivos que ya existan.
  -ExportarA E:\                  crea esa copia (E:\HISTORIA_Addons) desde un PC que ya los tiene.
  -PasarProyecto <carpeta>        pasa al juego el contenido de un pack que el Epic Games Launcher creo como proyecto.
  -Preparar                       cuando ya estan los packs: los ordena, prepara texturas, planta los arboles y construye la ciudad.

  Los packs que faltan y no se pueden copiar los anade Claude desde Fab: skill instalar-addons.
  Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/InstalarAddons.ps1 [...]
#>
param(
    [switch]$Estado,
    [string]$CopiarDesde = '',
    [string]$ExportarA = '',
    [string]$PasarProyecto = '',
    [switch]$Preparar
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Comun.ps1"
Set-Location $RaizProyecto

function Get-LibreGB([string]$ruta) {
    $raiz = [IO.Path]::GetPathRoot($ruta)
    try { return [math]::Round(([IO.DriveInfo]$raiz).AvailableFreeSpace / 1e9, 1) } catch { return $null }   # carpeta de red
}

function Invoke-Copia([string]$de, [string]$a, [string[]]$extra) {
    & robocopy $de $a /E /MT:8 /R:2 /W:2 /NFL /NDL /NP /NJH /NJS @extra | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Fallo al copiar $de (robocopy $LASTEXITCODE)" }
    $global:LASTEXITCODE = 0
}

function Show-Estado {
    $faltan = @(); $hay = 0
    foreach ($a in (Get-ListaFab | Where-Object { $_.instalar })) {
        if (Test-AddonFab $a -Completo) { $hay++ } else { $faltan += $a }
    }
    Write-Host "Add-ons de Fab: $hay instalados, $($faltan.Count) por instalar. Espacio libre: $(Get-LibreGB $RaizProyecto) GB"
    if ($faltan.Count) {
        $gb = ($faltan | ForEach-Object { if ($_.descarga_mb) { $_.descarga_mb } else { $_.mb } } | Measure-Object -Sum).Sum / 1000
        Write-Host ("Lo que falta ocupa unos {0:N0} GB (deja 40 GB mas de margen)." -f $gb)
        # Primero lo que el mapa ya usa; despues, de menos a mas pesado
        foreach ($a in ($faltan | Sort-Object @{e = { -not $_.obligatorio } }, @{e = { if ($_.descarga_mb) { $_.descarga_mb } else { [int]$_.mb } } })) {
            $mb = $(if ($a.descarga_mb) { $a.descarga_mb } else { $a.mb })
            Write-Falta ("{0} | autor: {1} | {2} MB | via {3}{4} | {5}" -f $a.nombre, $a.autor, $mb, $a.via, $(if ($a.obligatorio) { ' | IMPRESCINDIBLE' } else { '' }), $a.enlace)
        }
    }
    if (Test-Construido 'arboles') { Write-Ok 'Arboles plantados, al dia.' } else { Write-Falta 'Arboles sin plantar o de una version antigua (-Preparar).' }
    if (Test-Construido 'pagoda') { Write-Ok 'Ciudad de la pagoda construida, al dia.' } else { Write-Falta 'Ciudad de la pagoda sin construir o de una version antigua (-Preparar).' }
}

if ($ExportarA) {
    $destino = Join-Path $ExportarA 'HISTORIA_Addons'
    # Todo lo de Content que Git ignora, menos lo que cada PC construye (arboles plantados y ciudades)
    $rutas = @(& git -c core.quotepath=off ls-files -o -i --exclude-standard --directory Content |
        Where-Object { $_ -notmatch '^Content/(__ExternalActors__|__ExternalObjects__)/GranContinente/' -and $_ -notmatch '^Content/Ciudades/' })
    $total = 0
    foreach ($r in $rutas) { $total += (Get-ChildItem -LiteralPath $r -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum }
    $libre = Get-LibreGB $ExportarA
    Write-Paso ("Copiando {0:N0} GB a {1} (libres: {2} GB)" -f ($total / 1e9), $destino, $libre)
    if ($null -ne $libre -and -not (Test-Path $destino) -and $libre -lt $total / 1e9 + 1) { throw 'No cabe en ese disco.' }
    foreach ($r in $rutas) {
        $r = $r.TrimEnd('/')
        if (Test-Path -LiteralPath $r -PathType Container) { Invoke-Copia (Join-Path $RaizProyecto $r) (Join-Path $destino $r) @() }
        else {
            $f = Join-Path $destino $r
            New-Item -ItemType Directory -Force (Split-Path $f) | Out-Null
            Copy-Item -LiteralPath $r $f
        }
    }
    Write-Ok "Copia lista en $destino. En el otro PC: Tools/InstalarAddons.ps1 -CopiarDesde <disco>\HISTORIA_Addons"
    exit 0
}

if ($CopiarDesde) {
    if (Test-EditorAbierto) { Write-Error2 'Cierra Unreal antes.'; exit 3 }
    $de = Join-Path $CopiarDesde 'Content'
    if (-not (Test-Path $de)) { throw "No encuentro $de" }
    Write-Paso "Copiando los add-ons desde $CopiarDesde (puede tardar bastante)"
    Invoke-Copia $de (Join-Path $RaizProyecto 'Content') @('/XC', '/XN', '/XO')     # solo lo que no existe
    Show-Estado
    exit 0
}

if ($PasarProyecto) {
    if (Test-EditorAbierto) { Write-Error2 'Cierra Unreal antes.'; exit 3 }
    $de = Join-Path $PasarProyecto 'Content'
    if (-not (Test-Path $de)) { throw "No encuentro $de" }
    $de = (Resolve-Path $de).Path
    if ($de.StartsWith($RaizProyecto + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Esa carpeta es del propio juego.' }
    # La portada de arranque del pack cambiaria la de HISTORIA; Collections y Developers son del editor
    $archivos = @(Get-ChildItem -LiteralPath $de -Recurse -File | Where-Object { $_.FullName.Substring($de.Length + 1) -notmatch '^(Collections|Developers)\\|^Splash\\(Ed)?Splash\.' })
    $choques = @($archivos | Where-Object {
        $f = Join-Path $RaizProyecto ('Content\' + $_.FullName.Substring($de.Length + 1))
        (Test-Path -LiteralPath $f) -and ((Get-Item -LiteralPath $f).Length -ne $_.Length -or (Get-FileHash -LiteralPath $f).Hash -ne (Get-FileHash -LiteralPath $_.FullName).Hash)
    })
    if ($choques.Count) {
        Write-Error2 "No se ha copiado nada: $($choques.Count) archivos ya existen en el juego con otro contenido (ver docs/PacksFab.md):"
        $choques | Select-Object -First 30 | ForEach-Object { Write-Host (' - ' + $_.FullName.Substring($de.Length + 1)) }
        exit 5
    }
    Write-Paso "Pasando $($archivos.Count) archivos al juego"
    Invoke-Copia $de (Join-Path $RaizProyecto 'Content') @('/XC', '/XN', '/XO', '/XD', (Join-Path $de 'Collections'), (Join-Path $de 'Developers'), '/XF', 'Splash.png', 'EdSplash.png', 'Splash.bmp', 'EdSplash.bmp')
    Write-Ok "Hecho. Comprueba con -Estado; despues se puede borrar $PasarProyecto (es solo la copia temporal)."
    exit 0
}

if ($Preparar) {
    if (Test-EditorAbierto) { Write-Error2 'Cierra Unreal antes.'; exit 3 }
    $faltan = @(Get-ListaFab | Where-Object { $_.obligatorio -and -not (Test-AddonFab $_) -and -not ($_.carpeta_fab -and (Test-Path $_.carpeta_fab)) })
    if ($faltan.Count) {
        Write-Error2 "Faltan packs imprescindibles: $(($faltan | ForEach-Object { $_.nombre }) -join ', ')"
        exit 4
    }
    Write-Paso 'Ordenando los packs y preparando sus texturas'
    & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/organizar_fab.py
    & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/preparar_texturas.py
    if (-not (Test-Construido 'arboles')) {
        Write-Paso 'Arboles, cesped, rocas y suelo (30-60 minutos)'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot/PrepararArboles.ps1" -Plantar
        if ($LASTEXITCODE -ne 0) { throw 'Fallo PrepararArboles.ps1' }
    }
    if (-not (Test-Construido 'pagoda')) {
        Write-Paso 'Ciudad de la pagoda (unos 45 minutos)'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot/PrepararCiudades.ps1" -Todo
        if ($LASTEXITCODE -ne 0) { throw 'Fallo PrepararCiudades.ps1' }
    }
    Show-Estado
    exit 0
}

Show-Estado
