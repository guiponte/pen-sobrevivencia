@echo off
cd /d "%~dp0"
rem Liga a IA local (llama.cpp) com o modelo que estiver em ia\modelos.
rem Para usar outro modelo:  iniciar-ia.bat caminho\do\modelo.gguf
set MODELO=
for %%f in (ia\modelos\*.gguf) do set MODELO=%%f
if not "%~1"=="" set MODELO=%~1
if "%MODELO%"=="" (
  echo Nao ha nenhum modelo .gguf na pasta ia\modelos.
  pause
  exit /b 1
)
echo A ligar a IA com o modelo %MODELO% na porta 8080...
ia\llama\llama-server.exe -m "%MODELO%" --host 127.0.0.1 --port 8080 -c 8192 --cache-ram 0
pause
