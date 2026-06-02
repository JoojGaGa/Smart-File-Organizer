@echo off
chcp 65001 >nul 2>&1
title Smart File Organizer - CLI

echo ======================================
echo   Smart File Organizer - 命令行版
echo ======================================
echo.

set "SCRIPT_DIR=%~dp0"
if exist "%SCRIPT_DIR%.venv\Scripts\python.exe" (
    set "PYTHON=%SCRIPT_DIR%.venv\Scripts\python.exe"
) else (
    set "PYTHON=python"
)

cd /d "%SCRIPT_DIR%"
%PYTHON% run.py %*

if errorlevel 1 (
    echo.
    echo [错误] 运行出错，请检查 Python 环境
    pause
)
