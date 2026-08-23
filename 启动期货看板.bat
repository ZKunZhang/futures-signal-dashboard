@echo off
chcp 65001 >nul
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel% equ 0 (
  py -3 launcher.py
  goto :end
)

where python >nul 2>nul
if %errorlevel% equ 0 (
  python launcher.py
  goto :end
)

echo 未找到 Python 3，请先从 https://www.python.org/downloads/ 安装。
pause

:end
