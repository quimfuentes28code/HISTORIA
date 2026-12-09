<#
  Ejecuta un script de Python del editor de Unreal sin que el usuario tenga que hacer clics.

  Modos:
    -Modo Editor      (por defecto) Abre el editor, ejecuta el script y lo cierra al terminar.
                      Necesario para crear niveles, colocar actores o hacer capturas.
    -Modo Commandlet  Sin ventana. Mas rapido; vale para importar o crear assets.
  Si el editor ya esta abierto, ejecuta el script ahi a mano (Output Log > Python):  py "ruta\script.py"
  o pidelo a Claude por MCP.

  Uso: powershell -ExecutionPolicy Bypass -File Tools\EjecutarPython.ps1 -Script Scripts\Python\crear_mapa_inicial.py
#>
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [ValidateSet('Editor', 'Commandlet')][string]$Modo = 'Editor',
    [string]$Argumentos = '',
    [int]$Minutos = 30,
    # Prepara las texturas antes de usarlas (sin esto, en capturas recien importadas se ven negras
    # porque el editor se cierra antes de terminar de prepararlas). Mas lento la primera vez.
    [switch]$TexturasCompletas
)

. "$PSScriptRoot\Comun.ps1"

$ue = Get-RutaUnreal
if (-not $ue) { Write-Error2 "No encuentro Unreal Engine $VersionUnreal."; exit 2 }
if (Test-EditorAbierto) { Write-Error2 'El editor ya esta abierto con el proyecto. Cierralo, o ejecuta el script desde el editor.'; exit 3 }

$rutaScript = (Resolve-Path (Join-Path $RaizProyecto $Script) -ErrorAction SilentlyContinue)
if (-not $rutaScript) { $rutaScript = Resolve-Path $Script -ErrorAction SilentlyContinue }
if (-not $rutaScript) { Write-Error2 "No existe el script $Script"; exit 4 }
$rutaScript = $rutaScript.Path

# Los scripts leen estas variables para saber que deben cerrar el editor al acabar y donde dejar el resultado.
$env:HISTORIA_CERRAR_AL_TERMINAR = '1'
$env:HISTORIA_ARGUMENTOS = $Argumentos
$resultado = Join-Path $RaizProyecto 'Saved\Historia\ultimo_resultado.txt'
New-Item -ItemType Directory -Force -Path (Split-Path $resultado) | Out-Null
if (Test-Path $resultado) { Remove-Item $resultado -Force }
$env:HISTORIA_RESULTADO = $resultado

Write-Paso "Ejecutando $rutaScript (modo $Modo)"
if ($Modo -eq 'Commandlet') {
    $exe = Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
    & $exe $Uproject -run=pythonscript "-script=$rutaScript" -unattended -nop4 -nosplash -stdout -FullStdOutLogOutput
    $codigo = $LASTEXITCODE
} else {
    $exe = Join-Path $ue 'Engine\Binaries\Win64\UnrealEditor.exe'
    # En UE 5.8, -ExecutePythonScript cierra el editor nada mas acabar el script (sin respetar esperas).
    # Por eso se usa -ExecCmds="py _lanzar.py": el lanzador ejecuta el script y el editor se cierra
    # cuando el script llama a historia_comun.terminar().
    $lanzador = (Join-Path $RaizProyecto 'Scripts\Python\_lanzar.py').Replace('\', '/')
    $env:HISTORIA_SCRIPT = $rutaScript
    if ($lanzador.Contains(' ')) {
        Write-Falta 'La ruta del proyecto tiene espacios: uso -ExecutePythonScript (las esperas no funcionaran).'
        $cmdPython = "-ExecutePythonScript=`"$rutaScript`""
    } else {
        $cmdPython = "-ExecCmds=`"py $lanzador`""
    }
    $argsEditor = @("`"$Uproject`"", $cmdPython, '-nosplash', '-nop4', '-log')
    if ($TexturasCompletas) { $argsEditor += '-dpcvars=Editor.AsyncTextureCompilation=0,r.Streaming.FullyLoadUsedTextures=1' }
    $p = Start-Process -FilePath $exe -ArgumentList $argsEditor -PassThru
    # Seguridad: si en -Minutos (30) no se ha cerrado (script colgado), se cierra a la fuerza.
    if (-not $p.WaitForExit($Minutos * 60 * 1000)) {
        Write-Falta "El editor no se cerro en $Minutos minutos; lo cierro a la fuerza."
        Stop-Process -Id $p.Id -Force
    }
    $codigo = $p.ExitCode
}

if (Test-Path $resultado) {
    Write-Paso 'Resultado del script:'
    Get-Content $resultado
    if ((Get-Content $resultado -Raw) -match 'ERROR') { exit 1 }
    exit 0
}
Write-Error2 "El script no dejo resultado (codigo $codigo). Mira Saved\Logs\HISTORIA.log"
exit 1
