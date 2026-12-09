# Construye en este PC las ciudades del Gran Continente hechas con packs de Fab (no van en Git: cada PC las construye
# y salen iguales). De momento, la Ciudad de la pagoda. Tarda unos 45 minutos (los cerezos, con todas sus flores, son lo mas lento). El editor debe estar CERRADO.
#  1. Scripts/Python/pagoda_modelos.py    calcula las formas de casas, templo, pagoda y cerezos (fuera de Unreal)
#  2. Tools/ciudad_pagoda_plano.py        calcula donde va cada camino, casa, arbol y objeto
#  3. Scripts/Python/pagoda_edificios.py  mete las formas en Unreal con sus materiales
#  4. Scripts/Python/ciudad_pagoda.py     lo coloca en L_GranContinente, con el rio y el estanque
#  5. pegar_arboles.py y arboles_lejanos.py  el terreno de la zona cambio: los arboles de alrededor, otra vez en el suelo
#  6. Tools/arboles_locales.py            apunta los archivos en .git/info/exclude para que no se suban
# Con -SoloPueblo se salta los pasos 1, 3 y 5 (para retocar el plano).
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararCiudades.ps1 [-SoloPueblo]

param([switch]$SoloPueblo)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz
. "$PSScriptRoot/Comun.ps1"

if (-not (Test-Path "Content/Asian_Village")) {
    throw "Falta el pack gratuito de Fab 'Stylized Eastern Village' (enlace en Tools/assets_fab.json)"
}
& python -c "import numpy, cv2" 2>$null
if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }

function Invoke-Paso([string]$Script, [string]$Argumentos = '') {
    if ($Argumentos) { & "$PSScriptRoot/EjecutarPython.ps1" -Script $Script -Argumentos $Argumentos -Minutos 180 }
    else { & "$PSScriptRoot/EjecutarPython.ps1" -Script $Script -Minutos 180 }
    if (Select-String -Path "Saved/Historia/ultimo_resultado.txt" -Pattern "^ERROR" -Quiet) { throw "Fallo $Script" }
}
if (-not $SoloPueblo) {
    Write-Host "==> Calculando las formas de casas, templo, pagoda, cerezos y objetos"
    & python Scripts/Python/pagoda_modelos.py --guardar
    if ($LASTEXITCODE -ne 0) { throw "Fallo pagoda_modelos.py" }
}
Write-Host "==> Calculando el plano de la ciudad"
& python Tools/ciudad_pagoda_plano.py
if ($LASTEXITCODE -ne 0) { throw "Fallo ciudad_pagoda_plano.py" }
if (-not $SoloPueblo) {
    Write-Host "==> Creando casas, cerezos y objetos en Unreal (lo mas largo: unos 25 minutos)"
    Invoke-Paso "Scripts/Python/pagoda_edificios.py"
}
if (-not (Test-Path "Content/Assets/PolyHaven/Suelos/T_rock_tile_floor_nor.uasset")) {
    Invoke-Paso "Scripts/Python/material_terreno.py" '{"solo_losas": true}'
}
Write-Host "==> Construyendo la ciudad en el mapa"
Invoke-Paso "Scripts/Python/ciudad_pagoda.py"
if (-not $SoloPueblo) {
    Write-Host "==> Plantando otra vez los arboles de alrededor (el terreno ha cambiado)"
    Invoke-Paso "Scripts/Python/pegar_arboles.py" '{"json": "pagoda_terreno.json"}'
    Invoke-Paso "Scripts/Python/arboles_lejanos.py"
}
& python Tools/arboles_locales.py
Set-Construido "pagoda"
Write-Host "[OK] Ciudad de la pagoda construida."
