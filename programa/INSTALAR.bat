@echo off
chcp 65001 >nul
REM Instala lo que le falta al programa (todo gratis). Se ejecuta una sola vez.
cd /d "%~dp0"
set PY=C:\Users\Pol\Videos\pillao-render\ComfyUI_windows_portable\python_embeded\python.exe
echo Instalando librerías extra en la carpeta libs...
"%PY%" -m pip install --target libs --no-deps imageio-ffmpeg
REM (25 dic) para medir los muebles foto a foto (levantar.py)
"%PY%" -c "import cv2" 2>nul || "%PY%" -m pip install --target libs --no-deps opencv-python-headless
if not exist config.json copy config.ejemplo.json config.json
if not exist cloudflared.exe (
  echo Descargando cloudflared (túnel gratuito de Cloudflare para recibir vídeos desde la web)...
  curl -L -o cloudflared.exe https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe
)
echo.
echo Listo. Abre config.json y cambia el "pin" por un código tuyo. Luego ejecuta ARRANCAR.bat
pause
