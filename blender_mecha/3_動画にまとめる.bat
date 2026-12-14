@echo off
chcp 65001 > nul
cd /d "%~dp0"
set BL=
for /d %%D in ("C:\Program Files\Blender Foundation\Blender*") do set BL=%%D\blender.exe
if "%BL%"=="" (echo Blender が見つかりません & pause & exit /b)
"%BL%" -b -P mecha_eevee.py -- video
echo mecha_eevee.mp4 ができました
pause
