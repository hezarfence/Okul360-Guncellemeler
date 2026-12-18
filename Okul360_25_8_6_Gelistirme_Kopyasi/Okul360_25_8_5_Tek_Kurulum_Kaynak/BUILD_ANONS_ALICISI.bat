@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Okul360 Anons Alicisi hazirlaniyor...
py -3.13 -m pip install --upgrade pillow pyinstaller
if errorlevel 1 (echo Gerekli paketler yuklenemedi.& pause& exit /b 1)
py -3.13 -m PyInstaller --noconfirm --clean --onefile --windowed --name Okul360_Anons_Alicisi --collect-all PIL Okul360_Anons_Alicisi.py
if errorlevel 1 (echo EXE olusturulamadi.& pause& exit /b 1)
echo Hazir: dist\Okul360_Anons_Alicisi.exe
pause
