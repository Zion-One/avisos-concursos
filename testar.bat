@echo off
cd /d "%~dp0"
py enviar.py --teste
if exist exemplo_email.html start "" exemplo_email.html
pause
