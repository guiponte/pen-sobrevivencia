@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Liga a IA numa janela minimizada (demora um pouco a carregar o modelo)
if exist ia\llama\llama-server.exe start "IA da pen" /min cmd /c iniciar-ia.bat
echo A iniciar o servidor da pen em http://localhost:8000
start "" http://localhost:8000
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 servidor\app.py
) else (
  python servidor\app.py
)
pause
