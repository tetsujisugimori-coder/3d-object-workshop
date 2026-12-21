@echo off
cd /d "%~dp0"
echo === Home LAN Mode (iPhone Safari Verification) ===
ipconfig | findstr /i "IPv4"
where py >nul 2>&1 && (py -3 serve.py --lan-stdin --no-open & goto done)
python serve.py --lan-stdin --no-open
:done
pause
