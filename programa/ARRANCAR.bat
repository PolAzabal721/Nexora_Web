@echo off
chcp 65001 >nul
REM Arranca el servidor: recibe vídeos desde la web y los procesa uno a uno. Deja esta ventana abierta.
cd /d "%~dp0"
"C:\Users\Pol\Videos\pillao-render\ComfyUI_windows_portable\python_embeded\python.exe" servidor.py
pause
