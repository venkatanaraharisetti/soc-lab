@echo off
rem Double-click to create the next SOC ticket PDF in the Tickets folder and open it.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0New-SocTicket.ps1" %*
if errorlevel 1 pause
