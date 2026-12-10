@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python serve.py --lan-stdin
) else (
  py -3 serve.py --lan-stdin
)
if errorlevel 1 pause
