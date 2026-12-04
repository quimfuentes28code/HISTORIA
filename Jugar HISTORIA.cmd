@echo off
rem Abre HISTORIA para jugar, sin el editor (va mucho mas fluido que Play dentro del editor)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Tools\Jugar.ps1" %*
