@echo off
chcp 65001 > nul
cd /d "%~dp0"
set BL=
for /d %%D in ("C:\Program Files\Blender Foundation\Blender*") do set BL=%%D\blender.exe
if "%BL%"=="" (echo Blender が見つかりません & pause & exit /b)
"%BL%" -b -P rival.py -- range0-1260
echo 描画が終わりました。rival_f フォルダに 1260 枚あるか確認してください（rival_f は消さない）
pause
