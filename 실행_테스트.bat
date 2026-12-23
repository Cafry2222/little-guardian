@echo off
chcp 65001 >nul
cd /d "%~dp0"
py main.py
if errorlevel 1 (
 echo Python 3가 설치되어 있는지 확인해 주세요.
 pause
)
