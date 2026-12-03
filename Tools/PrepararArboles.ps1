# Prepara los arboles, las rocas y las texturas del suelo del Gran Continente en este PC
# (una sola vez por PC; no van en Git porque ocupan mas de 1 GB).
#  1. Descarga de Poly Haven (CC0) los modelos de la lista y las texturas del suelo.
#  2. Los importa en Unreal (/Game/Assets/PolyHaven/<id>) y crea el material del terreno (material_terreno.py).
#  Con -Plantar, ademas: calcula donde va cada arbol (Tools/arboles_mapa.py) y los planta en L_GranContinente
#  (Scripts/Python/colocar_arboles_mapa.py). Los arboles ya plantados SI estan en Git: el companero no necesita -Plantar,
#  solo descargar e importar los modelos para que se vean.
# El editor debe estar CERRADO.
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararArboles.ps1 [-Plantar] [-Densidad 2.0]

param(
    [double]$Densidad = 2.0,
    [switch]$Plantar
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz

$Ids = @("fir_tree_01", "fir_sapling_medium", "pine_sapling_medium", "jacaranda_tree", "island_tree_01", "island_tree_02",
         "island_tree_03", "searsia_burchellii", "searsia_lucida", "dead_tree_trunk", "dead_tree_trunk_02", "quiver_tree_01",
         "quiver_tree_02", "tree_small_02", "shrub_01", "shrub_02",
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
    & python Tools/extraer_alfa.py
    $sinImportar = @($Ids | Where-Object { -not (Test-Path "Content/Assets/PolyHaven/$_") })
    if ($sinImportar.Count -gt 0) {
        Write-Host "==> Importando en Unreal (tarda unos 15 minutos)"
        $json = '{"solo":["' + ($sinImportar -join '","') + '"]}'
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/importar_assets.py -Modo Commandlet -Argumentos $json
        Write-Host "==> Hojas con transparencia y Nanite"
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/arreglar_follaje.py -Modo Commandlet -Argumentos $json
    }
    if (-not (Test-Path "Content/Assets/PolyHaven/Suelos")) {
        Write-Host "==> Texturas del suelo (Poly Haven) y material del terreno"
        & python Tools/descargar_texturas_terreno.py
        if ($LASTEXITCODE -ne 0) { throw "Fallo la descarga de las texturas del suelo" }
        & python -c "import numpy, cv2" 2>$null
        if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }
        & python Tools/generador_mapa/capas_material.py
        & "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/material_terreno.py
    }
}

if (-not $Plantar) { Write-Host "[OK] Arboles, rocas y suelo listos."; exit 0 }
Write-Host "==> Calculando la posicion de cada arbol"
& python -c "import numpy, cv2" 2>$null
if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }
& python Tools/arboles_mapa.py --densidad $Densidad
if ($LASTEXITCODE -ne 0) { throw "Fallo arboles_mapa.py" }

Write-Host "==> Plantando los arboles en L_GranContinente"
& "$PSScriptRoot/EjecutarPython.ps1" -Script Scripts/Python/colocar_arboles_mapa.py

