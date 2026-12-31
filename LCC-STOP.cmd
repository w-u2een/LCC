@echo off
setlocal
if not defined LUMI_HOME set "LUMI_HOME=%LOCALAPPDATA%\LumiCommandCenter"
if not exist "%LUMI_HOME%" mkdir "%LUMI_HOME%"
>>"%LUMI_HOME%\STOP.latched" echo STOP
if errorlevel 1 echo ERROR: STOP marker failed. Check workers immediately.
set "EXE=%~dp0runtime\python.exe"
if not exist "%EXE%" set "EXE=python"
"%EXE%" -B "%~dp0agent-orchestrator\scripts\guard.py" stop
if errorlevel 1 echo Check marker and workers now. Remote billing may continue.
pause
