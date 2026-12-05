@echo off
chcp 65001 >nul
title Cai dat So tay ma co phieu
set "DICH=%USERPROFILE%\SoTayMa"
echo.
echo  Dang cai So tay ma co phieu vao: %DICH%
echo.
robocopy "%~dp0." "%DICH%" /E /XD __pycache__ .git /XF cai_dat.bat /NFL /NDL /NJH /NJS >nul
copy /Y "%~dp0cai_dat.bat" "%DICH%\cai_dat.bat" >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%DICH%\tao_loi_tat.ps1" "%DICH%"
schtasks /Create /F /SC DAILY /ST 17:45 /TN "SoTayMa_QuetTuan" /TR "\"%DICH%\quet_so_lieu.bat\" tu_dong" >nul 2>&1
if %errorlevel%==0 (echo  - Da hen gio tu quet 17h45 moi ngay (sau gio dong cua)) else (echo  - Khong tao duoc lich tu quet - van dung binh thuong)
echo  - Da tao bieu tuong tren Desktop: "So tay ma co phieu" va "Quet so lieu so tay"
echo.
echo  Dang quet so lieu lan dau (gia, KQKD 8 quy, tin tuc, khoi ngoai...) - khoang 10-20 phut...
echo.
call "%DICH%\quet_so_lieu.bat" tu_dong
start "" "%DICH%\So tay ma co phieu.html"
echo.
echo  XONG. Lan sau bam bieu tuong "So tay ma co phieu" tren Desktop de xem.
echo.
pause
