@echo off
if not exist "%~dp0app\server.ps1" goto missing
start "" powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0app\server.ps1"
exit /b 0
:missing
chcp 65001 >nul
echo Please extract the whole ZIP folder first, then run Budget.cmd again.
echo יש לחלץ קודם את כל התיקייה מקובץ ה-ZIP, ואז להפעיל שוב.
pause
