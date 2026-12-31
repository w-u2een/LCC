@echo off
setlocal
rem Latch before Conda startup. The guard also persists the stop in SQLite.
>>"D:\Spring\AgentOrchestrator\STOP.latched" echo STOP
if exist "D:\Spring\AgentOrchestrator\STOP.latched" echo Local STOP marker present. Verifying guard state...
call "%USERPROFILE%\miniconda3\condabin\conda.bat" run --no-capture-output -n py312 python -B "%USERPROFILE%\.codex\skills\agent-orchestrator\scripts\guard.py" stop
if errorlevel 1 (echo STOP sync failed - verify marker and processes immediately) else (echo STOP latched. Remote billing may continue.)
pause
