@echo off
setlocal
cd /d "%~dp0"
if not exist "results\evaluation.json" goto missing
if not exist "results\candidate.json" goto missing
if not exist "results\ready.txt" goto missing
if not exist ".env" goto missing
echo Local research only. Do not use these estimates for hiring.
docker volume inspect aihire-classic_data >nul 2>&1 || goto failed
if not exist "ml\active" mkdir "ml\active"
if exist "ml\active\research.json" copy /y "ml\active\research.json" "ml\active\previous.json" >nul
copy /y "results\candidate.json" "ml\active\research.json" >nul || goto missing

docker compose up -d --build --wait --wait-timeout 300 || goto failed
docker compose restart app || goto failed
docker compose up -d --wait --wait-timeout 300 || goto failed
start "" http://localhost:8001
call Check-Behavior.cmd
exit /b
:failed
echo Check Docker Desktop and the error above.
pause
exit /b 1
:missing
echo Check .env and complete Train-Behavior.cmd first.
pause
exit /b 1
