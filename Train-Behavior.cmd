@echo off
setlocal
cd /d "%~dp0"
set "SOURCE=%USERPROFILE%\Downloads\AIHire-Classic-1.3\AIHire-Classic-1.3"
if exist "%CD%\ml\dataset\evaluation.json" set "SOURCE=%CD%"
if not "%~1"=="" set "SOURCE=%~f1"
if not exist "%SOURCE%\ml\dataset\.features-v1\" goto missing
if not exist "%SOURCE%\ml\dataset\evaluation.json" goto missing
echo Using read-only cache at "%SOURCE%\ml\dataset"
if not exist ".env" if exist "%SOURCE%\.env" copy /-y "%SOURCE%\.env" ".env" >nul
if not exist "results" mkdir "results"
if exist "results\ready.txt" del "results\ready.txt"
echo Preparing CPU trainer. First build downloads dependencies.
docker build -f Dockerfile.compare -t aihire-compare:1.4 .
if errorlevel 1 goto failed
docker run --rm --network none -v "%SOURCE%\ml\dataset:/work/ml/dataset:ro" -v "%CD%\results:/work/results" aihire-compare:1.4
if errorlevel 1 goto failed
if not exist "results\report.pdf" goto failed
echo Classic 1.4 comparison completed>results\ready.txt
echo Review the PDF before enabling any local experiments.
start "" "%CD%\results\report.pdf"
pause
exit /b 0
:missing
echo Could not locate the previous results. Keep your original 1.3 folder intact.
echo Provide the folder containing compose.yaml as the first argument.
echo Example: .\Train-Behavior.cmd "D:\My Projects\AIHire-Classic-1.3"
pause
exit /b 1
:failed
echo Comparison failed. Check Docker Desktop and the error above.
echo Your source data and existing active model were left unchanged.
pause
exit /b 1
