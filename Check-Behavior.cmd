@echo off
cd /d "%~dp0"
docker compose exec app python -c "from server.voice import behavior_model; print('Classifier status',behavior_model()[0])"
pause
