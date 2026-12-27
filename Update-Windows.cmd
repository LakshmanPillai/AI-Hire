@echo off
setlocal
cd /d "%~dp0"
if not exist ".env" (
  echo Copy your current AIHire-Classic .env file into this folder before updating.
  echo Use the same folder as this script. Do not share the file.
  pause
  exit /b 1
)
docker volume inspect aihire-classic_data >nul 2>&1
if errorlevel 1 (
  echo Start Docker Desktop and verify the existing aihire-classic_data volume before updating.
  pause
  exit /b 1
)
call Start-Windows.cmd
