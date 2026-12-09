<#
Abre el juego (modo -game, sin editor) en un mapa, saca fotos de la pantalla tras unos segundos y lo cierra.
Sirve para revisar cosas que solo existen al jugar (p. ej. el cesped y las piedras del dispersor).
Uso: powershell -File Tools/FotoJuego.ps1 [-Mapa /Game/GranContinente/Mapas/L_GranContinente] [-Esperas "60,90"]
Fotos en Saved/Capturas/juego_<n>.png (captura de la pantalla entera: no tapes la ventana del juego).
Con -Puntos "x,y,z,giro,cabeceo[,volando];..." (cm y grados) el juego se dibuja sin ventana, coloca al personaje en
cada punto, espera -Espera segundos y saca Saved/Capturas/juego_ir_<n>.png (lo hace HistoriaCharacter.cpp).
-Extra: mas opciones para el juego, p. ej. "-dpcvars=r.MotionBlurQuality=0".
#>
param(
    [string]$Mapa = '/Game/GranContinente/Mapas/L_GranContinente',
    [string]$Esperas = '60,90',
    [string]$Puntos = '',
    [int]$Espera = 25,
    [string]$Extra = ''
)
. "$PSScriptRoot\Comun.ps1"
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
$ue = Get-RutaUnreal
if (-not $ue) { Write-Error2 "No encuentro Unreal Engine $VersionUnreal."; exit 2 }
if (Test-EditorAbierto) { Write-Error2 'El editor esta abierto. Cierralo antes.'; exit 3 }
$exe = Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor.exe'
$proyecto = Join-Path $RaizProyecto 'HISTORIA.uproject'
$carpeta = Join-Path $RaizProyecto 'Saved\Capturas'
New-Item -ItemType Directory -Force -Path $carpeta | Out-Null
if ($Puntos) {
    $argumentos = @("`"$proyecto`"", $Mapa, '-game', '-RenderOffScreen', '-ResX=1920', '-ResY=1080', '-ForceRes', '-windowed',
        "-HistoriaIr=`"$Puntos`"", "-HistoriaFoto=$Espera", '-unattended', '-nosound', "$Extra ")
    Remove-Item (Join-Path $carpeta 'juego_ir_*.png') -ErrorAction SilentlyContinue
    $p = Start-Process -FilePath $exe -ArgumentList $argumentos -PassThru
    $limite = 120 + $Espera * ($Puntos.Split(';').Count + 2)
    if (-not $p.WaitForExit($limite * 1000)) { Stop-Process -Id $p.Id -Force; Write-Host 'Tiempo agotado' }
    Get-ChildItem (Join-Path $carpeta 'juego_ir_*.png') | ForEach-Object { Write-Host "Foto: $($_.FullName)" }
    exit 0
}
$argumentos = @("`"$proyecto`"", $Mapa, '-game', '-ResX=1920', '-ResY=1080', '-fullscreen', '-log')
$p = Start-Process -FilePath $exe -ArgumentList $argumentos -PassThru
$inicio = Get-Date
$n = 0
foreach ($e in $Esperas.Split(',')) {
    while (((Get-Date) - $inicio).TotalSeconds -lt [double]$e) { Start-Sleep -Milliseconds 500 }
    if ($p.HasExited) { break }
    $pantalla = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object System.Drawing.Bitmap $pantalla.Width, $pantalla.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($pantalla.Location, [System.Drawing.Point]::Empty, $pantalla.Size)
    $archivo = Join-Path $carpeta ("juego_{0}.png" -f $n)
    $bmp.Save($archivo, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    Write-Host "Foto: $archivo"
    $n++
}
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
