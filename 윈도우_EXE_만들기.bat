@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [1/2] PyInstaller 설치 중...
py -m pip install --upgrade pyinstaller
if errorlevel 1 (
  echo Python 설치를 확인해 주세요.
  pause
  exit /b 1
)
echo [2/2] Windows EXE 생성 중...
py -m PyInstaller --noconfirm --onefile --windowed --name "꼬마수호대" --add-data "map_bg.png;." main.py
if errorlevel 1 (
  echo EXE 생성에 실패했습니다.
  pause
  exit /b 1
)
echo.
echo 완료: dist\꼬마수호대.exe
pause
