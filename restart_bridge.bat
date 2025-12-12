@echo off
echo Restarting Zotero Bridge Server...
echo.

echo Stopping old server...
taskkill /F /FI "WINDOWTITLE eq Zotero Bridge Server*" 2>nul
taskkill /F /FI "IMAGENAME eq python.exe" /FI "MEMUSAGE gt 50000" 2>nul
timeout /t 2 /nobreak >nul

echo Starting new server...
cd /d C:\Users\jayw\Projects\zotero-bridge
start "Zotero Bridge Server" cmd /k ".venv\Scripts\activate && python zotero_bridge.py"

echo.
echo Server restarted! Check the new window for output.
pause
