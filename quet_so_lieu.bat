@echo off
chcp 65001 >nul
cd /d %~dp0
set "PY=python"
where py >nul 2>nul && set "PY=py"
%PY% quet_doc_lap.py
if "%1"=="tu_dong" exit /b
echo.
echo Xong - mo bieu tuong "So tay ma co phieu" tren Desktop de xem
pause
