@echo off
chcp 65001 > nul
cd /d "%~dp0"
set BL=
for /d %%D in ("C:\Program Files\Blender Foundation\Blender*") do set BL=%%D\blender.exe
if "%BL%"=="" (echo Blender が見つかりません & pause & exit /b)
"%BL%" -b -P mecha_eevee.py -- full
echo 描画が終わりました。frames_eevee フォルダに 1260 枚あるか確認してください
type render_log.txt | findstr TOTAL
pause
