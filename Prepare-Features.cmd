@echo off
setlocal
cd /d "%~dp0"
if not exist "ml\dataset" mkdir "ml\dataset"
dir /b /s "ml\dataset\TrainLabels.csv" >nul 2>&1
if errorlevel 1 (
 echo Extract the complete DAiSEE dataset into ml\dataset first. See BEHAVIOR.md.
 start "" "%CD%\ml\dataset"
 pause
 exit /b 1
)
echo Building the local trainer. Keep Docker Desktop open.
docker build -f Dockerfile.train -t aihire-research-trainer .
if errorlevel 1 goto failed
docker run --rm --network none -v "%CD%\ml\dataset:/work/ml/dataset" aihire-research-trainer
if errorlevel 1 goto failed
echo Baseline complete. Now run Train-Behavior.cmd to compare models.
start "" notepad.exe "%CD%\ml\dataset\evaluation.json"
pause
exit /b 0
:failed
echo Training stopped. Check the error above. Rerun to reuse extracted features.
pause
exit /b 1
