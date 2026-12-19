@echo off
rem Double-click to snapshot the lab's recent logs into logs\<date_time>\
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows\Export-LabLogs.ps1" %*
pause
