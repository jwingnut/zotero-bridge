@echo off
echo Starting Zotero Bridge Server...
echo Make sure Zotero is running!
echo.
cd /d C:\Users\jayw\Projects\zotero-bridge
call .venv\Scripts\activate
python zotero_bridge.py
pause
