@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env
docker compose up -d --build --wait --wait-timeout 300
if errorlevel 1 (
  echo Check that Docker Desktop is running and port 8001 is free.
  docker compose logs --tail 25 app
  pause
  exit /b 1
)
start "" http://localhost:8001
