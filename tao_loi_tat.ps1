param([string]$Dich = "$env:USERPROFILE\SoTayMa")
$ws = New-Object -ComObject WScript.Shell
$desk = [Environment]::GetFolderPath('Desktop')
Remove-Item "$desk\So tay ma co phieu.lnk","$desk\Quet so lieu so tay.lnk" -ErrorAction SilentlyContinue

$l = $ws.CreateShortcut("$desk\So tay ma co phieu.lnk")
$l.TargetPath = "$Dich\So tay ma co phieu.html"
$l.WorkingDirectory = $Dich
$l.IconLocation = "$Dich\so_tay.ico,0"
$l.Description = "Mo so tay ma co phieu"
$l.Save()

$l = $ws.CreateShortcut("$desk\Quet so lieu so tay.lnk")
$l.TargetPath = "$Dich\quet_so_lieu.bat"
$l.WorkingDirectory = $Dich
$l.IconLocation = "$Dich\quet.ico,0"
$l.Description = "Quet so lieu moi cho so tay"
$l.Save()
