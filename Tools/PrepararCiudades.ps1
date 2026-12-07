# Construye en este PC las ciudades del Gran Continente hechas con packs de Fab (no van en Git: cada PC las construye
# y salen iguales). De momento, la Ciudad de la pagoda. Tarda unos 10 minutos. El editor debe estar CERRADO.
#  1. Scripts/Python/pagoda_edificios.py  monta los edificios con las piezas del pack (solo si faltan, o con -Todo)
#  2. Tools/ciudad_pagoda_plano.py        calcula donde va cada casa, calle y arbol
#  3. Scripts/Python/ciudad_pagoda.py     lo coloca en L_GranContinente
#  4. Tools/arboles_locales.py            apunta los archivos en .git/info/exclude para que no se suban
# Uso: powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/PrepararCiudades.ps1 [-Todo]

param([switch]$Todo)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz
. "$PSScriptRoot/Comun.ps1"

if (-not (Test-Path "Content/Asian_Village")) {
    throw "Falta el pack gratuito de Fab 'Stylized Eastern Village' (enlace en Tools/assets_fab.json)"
}
& python -c "import numpy, cv2" 2>$null
if ($LASTEXITCODE -ne 0) { & python -m pip install --quiet numpy opencv-python-headless }

function Invoke-Paso([string]$Script) {
    & "$PSScriptRoot/EjecutarPython.ps1" -Script $Script
    if (Select-String -Path "Saved/Historia/ultimo_resultado.txt" -Pattern "^ERROR" -Quiet) { throw "Fallo $Script" }
}
if ($Todo -or -not (Test-Path "Content/Ciudades/Pagoda/SM_Pagoda_Muralla.uasset") -or -not (Test-Path "Saved/Historia/pagoda/medidas.json")) {
    Write-Host "==> Montando los edificios de la Ciudad de la pagoda"
    Invoke-Paso "Scripts/Python/pagoda_edificios.py"
}
Write-Host "==> Calculando el plano de la ciudad"
& python Tools/ciudad_pagoda_plano.py
if ($LASTEXITCODE -ne 0) { throw "Fallo ciudad_pagoda_plano.py" }
Write-Host "==> Construyendo la ciudad en el mapa"
Invoke-Paso "Scripts/Python/ciudad_pagoda.py"
& python Tools/arboles_locales.py
Set-Construido "pagoda"
Write-Host "[OK] Ciudad de la pagoda construida."
