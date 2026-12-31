@echo off
setlocal
cd /d "%~dp0"
docker info >nul 2>&1 || goto fail
docker compose build dev || goto fail
docker compose up -d --no-build --pull never --wait || goto fail
echo Dev http://dev.localhost:3201   Recette http://recette.localhost:3202   Production de demonstration http://production.localhost:3203
start "" http://recette.localhost:3202
pause
exit /b 0
:fail
echo Verifier Docker Desktop en mode Linux et les ports 3201 a 3203.
pause
exit /b 1
