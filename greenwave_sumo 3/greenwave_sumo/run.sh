#!/usr/bin/env bash
# Chạy trên macOS / Linux:  bash run.sh
cd "$(dirname "$0")"
PY=${PY:-python3}
command -v $PY >/dev/null 2>&1 || PY=python
if ! $PY -c "import sumo, traci, sumolib, pandas, matplotlib" >/dev/null 2>&1; then
  echo "Lần đầu chạy: đang cài thư viện cần thiết..."
  $PY -m pip install -r requirements.txt || { echo "Cài đặt thất bại."; exit 1; }
fi
if ! $PY -c "import tkinter" >/dev/null 2>&1; then
  echo "Python này thiếu tkinter (giao diện cửa sổ). Ubuntu: sudo apt install python3-tk ; macOS: brew install python-tk"
  exit 1
fi
$PY launcher.py
