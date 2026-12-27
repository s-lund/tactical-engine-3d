@echo off
title Workshop monster studies
if exist "%~dp0..\..\engine-backend\.venv\Scripts\python.exe" (
  "%~dp0..\..\engine-backend\.venv\Scripts\python.exe" "%~dp0serve.py" --open
) else (
  python "%~dp0serve.py" --open
)
if errorlevel 1 pause
