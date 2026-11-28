@echo off
rem Double-click this file to start the AI Support Ticket Copilot demo.
rem It runs app\demo_launcher.py with the Python bundled in the python folder, so nothing
rem needs to be installed. The demo opens in your browser at http://127.0.0.1:8765.
rem Close this window (or press Ctrl+C) to stop it.

title AI Support Ticket Copilot demo
cd /d "%~dp0"

if not exist "python\python.exe" goto not_extracted

"python\python.exe" "app\demo_launcher.py" "demo-data"
rem Keep the window open after a problem, so the message can be read.
if errorlevel 1 pause
exit /b

:not_extracted
echo Can't find the bundled Python next to this file.
echo Extract the whole ZIP first (right-click it, then Extract All), then double-click
echo "Start Ticket Copilot Demo.cmd" in the extracted folder.
pause
exit /b 1
