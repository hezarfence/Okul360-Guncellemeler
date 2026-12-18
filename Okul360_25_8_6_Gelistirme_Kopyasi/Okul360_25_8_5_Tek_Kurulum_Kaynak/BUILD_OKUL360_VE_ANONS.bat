@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ================================================
echo OKUL360 25.8.5 - WINDOWS DERLEME
echo ================================================
where py >nul 2>nul
if errorlevel 1 (echo HATA: Python Launcher bulunamadi. Python 3.11+ kurun.& pause& exit /b 1)
py -3 --version
if errorlevel 1 (echo HATA: Python 3 bulunamadi.& pause& exit /b 1)
if not exist static\index.html (echo HATA: static\index.html bulunamadi.& pause& exit /b 1)
py -3 -m pip install --upgrade pip
if errorlevel 1 goto :fail
py -3 -m pip install -r requirements-build.txt
if errorlevel 1 goto :fail
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
py -3 -m PyInstaller --noconfirm --clean --onedir --contents-directory . --console --name Okul360 --add-data "static;static" --hidden-import openpyxl --hidden-import docx --collect-submodules openpyxl --collect-submodules docx app.py
if errorlevel 1 goto :fail
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name Okul360_Anons_Alicisi --collect-all PIL Okul360_Anons_Alicisi.py
if errorlevel 1 goto :fail
if not exist "dist\Okul360\Okul360.exe" goto :fail
if not exist "dist\Okul360\static\index.html" goto :fail
if not exist "dist\Okul360_Anons_Alicisi.exe" goto :fail
> "dist\OKUL360_25_8_5_BUILD_OK.txt" echo Okul360 25.8.5 Windows build completed.
echo.
echo BASARILI: Windows EXE dosyalari dist klasorunde.
echo Simdi BUILD_KURULUM_EXE.bat dosyasini calistirin.
pause
exit /b 0
:fail
echo.
echo HATA: Derleme tamamlanamadi. Yukaridaki hata mesajini kontrol edin.
pause
exit /b 1
