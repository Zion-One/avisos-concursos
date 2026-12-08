@echo off
set "ARQ=%USERPROFILE%\segredo_concursos.txt"
if not exist "%ARQ%" (
  echo EMAIL_REMETENTE=
  echo SENHA_APP=
  echo EMAIL_DESTINO=
) > "%ARQ%.novo"
if not exist "%ARQ%" ren "%ARQ%.novo" segredo_concursos.txt
if exist "%ARQ%.novo" del "%ARQ%.novo"
start "" notepad "%ARQ%"
