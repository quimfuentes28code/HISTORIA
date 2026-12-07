# Prepara los arboles, las rocas y las texturas del suelo del Gran Continente en este PC
# (una sola vez por PC; no van en Git porque ocupan mas de 1 GB).
#  1. Descarga de Poly Haven (CC0) los modelos de la lista y las texturas del suelo.
#  2. Los importa en Unreal (/Game/Assets/PolyHaven/<id>) y crea el material del terreno (material_terreno.py).
#  3. Si en este PC aun no hay arboles plantados (o con -Plantar): calcula donde va cada arbol (Tools/arboles_mapa.py)
#     y los planta en L_GranContinente (Scripts/Python/colocar_arboles_mapa.py). Los arboles plantados NO van en Git
#     (unos 400 MB): cada PC los planta y salen iguales (misma semilla). Tools/arboles_locales.py los apunta en
#     .git/info/exclude para que no se suban.
# El editor debe estar CERRADO.
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararArboles.ps1 [-Plantar] [-Densidad 3.5]

param(
    [double]$Densidad = 3.5,
    [switch]$Plantar
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz
. "$PSScriptRoot/Comun.ps1"

$Ids = @("fir_tree_01", "fir_sapling_medium", "pine_sapling_medium", "jacaranda_tree", "island_tree_01", "island_tree_02",
         "island_tree_03", "searsia_burchellii", "searsia_lucida", "dead_tree_trunk", "dead_tree_trunk_02", "quiver_tree_01",
         "quiver_tree_02", "tree_small_02", "shrub_01", "shrub_02",
         "pine_tree_01", "fir_sapling", "pine_sapling_small", "othonna_cerarioides", "wild_rooibos_bush", "shrub_03",
         "shrub_04", "dead_quiver_trunk", "tree_stump_01",
         "rock_09", "rock_07", "rock_moss_set_01", "rock_moss_set_02", "boulder_01", "namaqualand_boulder_02",
         "namaqualand_boulder_04", "rock_face_01", "rock_face_02", "stone_01",
         "grass_bermuda_01", "weed_plant_02", "dandelion_01", "flower_ursinia")

if ($true) {
    $faltan = @($Ids | Where-Object { -not (Test-Path "SourceAssets/PolyHaven/$_") })
    if ($faltan.Count -gt 0) {
        Write-Host "==> Descargando de Poly Haven: $($faltan -join ', ')"
        & python Tools/descargar_polyhaven.py @faltan --resolucion 1k
        if ($LASTEXITCODE -ne 0) { throw "Fallo la descarga" }
    }
    & python -c "import numpy, cv2" 2>$null
    if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }
    Write-Host "==> Hojas de los arboles en 2k (de cerca se ven nitidas)"
    & python Tools/hojas_2k.py
    & python Tools/extraer_alfa.py
    $sinImportar = @($Ids | Where-Object { -not (Test-Path "Content/Assets/PolyHaven/$_") })
    $hojas2k = @($Ids | Where-Object { (Test-Path "Content/Assets/PolyHaven/$_") -and
        (Get-ChildItem "SourceAssets/PolyHaven/$_/textures" -Filter "*_alpha_2k.png" -ErrorAction SilentlyContinue) -and
        -not (Get-ChildItem "Content/Assets/PolyHaven/$_" -Filter "*_alpha_2k.uasset" -ErrorAction SilentlyContinue) })
    if ($hojas2k.Count -gt 0) {
        Write-Host "==> Poniendo las hojas en 2k"
        $json = '{"solo":["' + ($hojas2k -join '","') + '"]}'
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/arreglar_follaje.py -Modo Commandlet -Argumentos $json
    }
    if ($sinImportar.Count -gt 0) {
        Write-Host "==> Importando en Unreal (tarda unos 15 minutos)"
        $json = '{"solo":["' + ($sinImportar -join '","') + '"]}'
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/importar_assets.py -Modo Commandlet -Argumentos $json
        Write-Host "==> Hojas con transparencia y Nanite"
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/arreglar_follaje.py -Modo Commandlet -Argumentos $json
    }
    # Suelos: se rehacen si falta alguna textura de la lista (capas + variantes por bioma de texturas_terreno.json)
    $cfgSuelo = Get-Content "SourceAssets/GranContinente/texturas_terreno.json" -Raw | ConvertFrom-Json
    $idsSuelo = @($cfgSuelo.capas.PSObject.Properties | ForEach-Object { $_.Value.id })
    if ($cfgSuelo.variantes) { $idsSuelo += @($cfgSuelo.variantes.PSObject.Properties | ForEach-Object { $_.Value.id }) }
    $faltaSuelo = @($idsSuelo | Where-Object { -not (Test-Path "Content/Assets/PolyHaven/Suelos/T_$($_)_diff.uasset") })
    if ($faltaSuelo.Count -gt 0) {
        Write-Host "==> Texturas del suelo (Poly Haven) y material del terreno"
        & python Tools/descargar_texturas_terreno.py
        if ($LASTEXITCODE -ne 0) { throw "Fallo la descarga de las texturas del suelo" }
        & python -c "import numpy, cv2" 2>$null
        if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }
        & python Tools/generador_mapa/capas_material.py
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/material_terreno.py
    }
}

Write-Host "==> Limitando las texturas gigantes (memoria de la tarjeta grafica)"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/optimizar_memoria.py -Modo Commandlet
Write-Host "==> Choques de las rocas y hojas que no desaparecen de lejos"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/rocas_colision.py
# Choque exacto de los arboles: su corteza simplificada (tambien las mallas de choque de los Megaplant)
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/choques_arboles.py -Modo Commandlet
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/hojas_lejos.py -Modo Commandlet
Write-Host "==> Tinendo de otono las hojas de los arboles de Fab (arce rojo, abedul amarillo, chopo naranja)"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/colores_otono.py -Modo Commandlet
Write-Host "==> Escarcha en los abetos y pinos del norte"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/nieve_arboles.py -Modo Commandlet
Write-Host "==> Preparando los materiales de plantas para el juego (si no, salen grises)"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/usos_materiales.py -Modo Commandlet

$plantados = [int](& python Tools/arboles_locales.py --contar)
if (-not $Plantar -and $plantados -gt 0) {
    Write-Host "==> Fotos de cada arbol para los arboles lejanos (impostores)"
    & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/fotos_impostores.py
    & python -c "import numpy, cv2" 2>$null
    if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }
    & python Tools/componer_impostores.py
    & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/arboles_lejanos.py
    & python Tools/arboles_locales.py
    Write-Host "[OK] Arboles, rocas y suelo listos ($plantados trozos de arboles plantados)."
    exit 0
}
Write-Host "==> Calculando la posicion de cada arbol"
& python -c "import numpy, cv2" 2>$null
if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }
& python Tools/arboles_mapa.py --densidad $Densidad
if ($LASTEXITCODE -ne 0) { throw "Fallo arboles_mapa.py" }

Write-Host "==> Plantando los arboles en L_GranContinente"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/colocar_arboles_mapa.py
Write-Host "==> Plantando cada arbol en el suelo real (ninguno flotando)"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/pegar_arboles.py
Write-Host "==> Fotos de cada arbol para los arboles lejanos (impostores)"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/fotos_impostores.py
& python Tools/componer_impostores.py
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/arboles_lejanos.py
& python Tools/arboles_locales.py
Set-Construido "arboles"
Write-Host "[OK] Arboles plantados."
