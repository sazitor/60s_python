@echo off
chcp 65001 > nul
cd /d "%~dp0"
set BL=
for /d %%D in ("C:\Program Files\Blender Foundation\Blender*") do set BL=%%D\blender.exe
if "%BL%"=="" (echo Blender が見つかりません。blender.org から入れてください & pause & exit /b)
echo 使う Blender: %BL%
"%BL%" -b -P mecha_eevee.py -- test
echo.
echo ===== 結果（render_log.txt）=====
type render_log.txt
pause
