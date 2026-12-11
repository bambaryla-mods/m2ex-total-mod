@echo off
rem Gather a mod's units into ..\..\UnitLibrary. Drag a mod folder onto this file,
rem or double-click to pick from the mods folder.
rem Uses the bundled runtime\python.exe when it is there, else Python from PATH (needs Pillow).
cd /d "%~dp0"
set "PY=runtime\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" gather.py %*
pause
