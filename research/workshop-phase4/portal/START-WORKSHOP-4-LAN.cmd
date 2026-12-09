@echo off
cd /d "%~dp0"
echo Use on a trusted home network only. Do not open a firewall port or forward ports.
echo Run ipconfig in another window to see the IPv4 address of the active adapter.
where py >nul 2>&1 && (py -3 serve.py --lan-stdin --no-open & goto done)
python serve.py --lan-stdin --no-open
:done
pause
