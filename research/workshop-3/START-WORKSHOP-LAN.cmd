@echo off
cd /d "%~dp0"
echo Private home LAN only. HTTP is not encrypted. Stop with Ctrl+C when done.
ipconfig
set /p LAN=Private IPv4 of this PC: 
py -3 serve.py --no-open --lan "%LAN%"
pause
