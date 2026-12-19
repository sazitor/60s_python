@echo off
chcp 65001 > nul
cd /d "%~dp0"
set BL=
for /d %%D in ("C:\Program Files\Blender Foundation\Blender*") do set BL=%%D\blender.exe
if "%BL%"=="" (echo Blender が見つかりません & pause & exit /b)
echo 使う Blender: %BL%
echo 1コマの秒数を測ります（still フォルダに8枚）
powershell -Command "Measure-Command { & '%BL%' -b -P rival.py -- still | Out-Null } | Select-Object -ExpandProperty TotalSeconds"
pause
