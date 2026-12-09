@echo off
cd /d "%~dp0"
where py >nul 2>&1 && (py -3 serve.py & goto done)
python serve.py
:done
pause
