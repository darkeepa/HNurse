@echo off
title HNurse - АРМ Старшей медсестры
echo ========================================================
echo   Запуск АРМ Старшей медицинской сестры (HNurse)
echo ========================================================
echo.
if exist venv\Scripts\python.exe (
    venv\Scripts\python.exe run.py
) else (
    python run.py
)
pause
