@echo off
rem Opens the unit viewer in your browser. Close this window to stop it.
rem Uses the bundled runtime\python.exe when it is there, else Python from PATH (needs Pillow).
cd /d "%~dp0"
set "PY=runtime\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" viewer.py %*
if errorlevel 1 pause
