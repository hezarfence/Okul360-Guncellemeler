@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==================================================
echo OKUL360 25.8.5 - TEK TUS WINDOWS KURULUM DERLEMESI
echo ==================================================
where py >nul 2>nul
if errorlevel 1 (echo HATA: Python Launcher bulunamadi. Python 3.11+ kurun.& pause& exit /b 1)
py -3 --version
if errorlevel 1 (echo HATA: Python 3 bulunamadi.& pause& exit /b 1)
if not exist "requirements-build.txt" (echo HATA: requirements-build.txt bulunamadi.& pause& exit /b 1)
if not exist "static\index.html" (echo HATA: static\index.html bulunamadi.& pause& exit /b 1)
echo.
echo [1/4] Gerekli Python paketleri kuruluyor...
py -3 -m pip install --upgrade pip || goto :fail
py -3 -m pip install -r requirements-build.txt || goto :fail
echo.
echo [2/4] Eski derleme ara dosyalari temizleniyor...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo.
echo [3/4] Okul360 sunucusu ve sinif anons alicisi derleniyor...
py -3 -m PyInstaller --noconfirm --clean --onedir --contents-directory . --console --name Okul360 --add-data "static;static" --hidden-import openpyxl --hidden-import docx --collect-submodules openpyxl --collect-submodules docx app.py || goto :fail
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name Okul360_Anons_Alicisi --collect-all PIL Okul360_Anons_Alicisi.py || goto :fail
if not exist "dist\Okul360\Okul360.exe" goto :fail
if not exist "dist\Okul360\static\index.html" goto :fail
if not exist "dist\Okul360_Anons_Alicisi.exe" goto :fail
> "dist\OKUL360_25_8_5_BUILD_OK.txt" echo Okul360 25.8.5 Windows build completed.
echo.
echo [4/4] Inno Setup 7 kurulumu olusturuluyor...
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (echo HATA: Inno Setup 7.1.1 bulunamadi.& echo Inno Setup yolunu kontrol edin.& pause& exit /b 1)
if not exist installer_output mkdir installer_output
"%ISCC%" "Okul360_Kurulum.iss" || goto :fail
if not exist "installer_output\Okul360_Tek_Kurulum_25_8_5_TEST.exe" goto :fail
echo.
echo BASARILI!
echo Kurulum: installer_output\Okul360_Tek_Kurulum_25_8_5_TEST.exe
echo Test klasoru: C:\Okul360_25_8_5_Test
echo Eski C:\Okul360 klasorune dokunulmaz.
pause
exit /b 0
:fail
echo.
echo HATA: Derleme tamamlanamadi. Yukaridaki hata mesajini kontrol edin.
pause
exit /b 1
