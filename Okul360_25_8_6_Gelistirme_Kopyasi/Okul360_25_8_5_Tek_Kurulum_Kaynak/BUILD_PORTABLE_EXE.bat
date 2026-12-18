@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  set PY=py -3
) else (
  set PY=python
)
%PY% -c "import PyInstaller" >nul 2>nul
if errorlevel 1 (
  echo PyInstaller kuruluyor...
  %PY% -m pip install pyinstaller
  if errorlevel 1 (
    echo PyInstaller kurulamadi. Internet baglantisini ve Python pip ayarlarini kontrol edin.
    pause
    exit /b 1
  )
)
%PY% -m PyInstaller --noconfirm --clean --onedir --console --name Okul360 --add-data "static;static" app.py
if errorlevel 1 (
  echo Tasınabilir uygulama olusturulamadi.
  pause
  exit /b 1
)
echo EXE hazir: dist\Okul360\Okul360.exe
pause
