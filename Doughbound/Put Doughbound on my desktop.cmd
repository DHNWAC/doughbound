@echo off
rem Makes one shortcut on the desktop, with the tomato icon. Nothing is installed.
setlocal
set "HERE=%~dp0"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Desktop'),'Doughbound.lnk'));$s.TargetPath=$env:HERE+'Doughbound.cmd';$s.WorkingDirectory=$env:HERE;$s.IconLocation=$env:HERE+'doughbound.ico';$s.WindowStyle=7;$s.Description='Your pizza kitchen';$s.Save()" && echo Done. Look for the tomato on your desktop. || echo That did not work. You can still open Doughbound.cmd in this folder.
timeout /t 4 >nul
