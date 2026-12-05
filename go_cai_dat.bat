@echo off
chcp 65001 >nul
schtasks /Delete /F /TN "SoTayMa_QuetTuan" >nul 2>&1
powershell -NoProfile -Command "$d=[Environment]::GetFolderPath('Desktop'); Remove-Item -ErrorAction SilentlyContinue \"$d\So tay ma co phieu.lnk\",\"$d\Quet so lieu so tay.lnk\""
echo Da go lich tu quet va bieu tuong Desktop. Thu muc %USERPROFILE%\SoTayMa ban tu xoa neu muon.
pause
