@echo off
chcp 65001 >nul
title Mo phong lan song xanh N1-N5 (SUMO)
cd /d "%~dp0"

rem ---- tim Python ---------------------------------------------------------
set "PY="
where python >nul 2>nul && set "PY=python"
if not defined PY (where py >nul 2>nul && set "PY=py -3")
if not defined PY (
  echo Khong tim thay Python. Hay cai Python 3.10 tro len tu https://www.python.org
  echo va tick o "Add python.exe to PATH" khi cai.
  pause
  exit /b 1
)

rem ---- lan dau: cai thu vien (eclipse-sumo da gom san sumo, sumo-gui, netconvert) ----
%PY% -c "import sumo, traci, sumolib, pandas, matplotlib, tkinter" >nul 2>nul
if errorlevel 1 (
  echo Lan dau chay: dang cai thu vien can thiet, mat vai phut...
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Cai dat that bai. Kiem tra ket noi mang roi chay lai run.bat.
    pause
    exit /b 1
  )
)

rem ---- mo cua so dieu khien -------------------------------------------------
%PY% launcher.py
if errorlevel 1 pause
