@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ================================================
echo OKUL360 25.8.5 - KURULUM PAKETI
echo ================================================
if not exist "dist\OKUL360_25_8_5_BUILD_OK.txt" (echo HATA: Once BUILD_OKUL360_VE_ANONS.bat calistirin.& pause& exit /b 1)
if not exist "dist\Okul360\Okul360.exe" (echo HATA: Sunucu EXE bulunamadi.& pause& exit /b 1)
if not exist "dist\Okul360_Anons_Alicisi.exe" (echo HATA: Anons alicisi EXE bulunamadi.& pause& exit /b 1)
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (echo HATA: Inno Setup 6 veya 7 bulunamadi.& echo Inno Setup kurup yeniden deneyin.& pause& exit /b 1)
if not exist installer_output mkdir installer_output
"%ISCC%" "Okul360_Kurulum.iss"
if errorlevel 1 (echo HATA: Inno Setup derlemesi basarisiz.& pause& exit /b 1)
if not exist "installer_output\Okul360_Tek_Kurulum_25_8_5_TEST.exe" (echo HATA: Beklenen EXE olusmadi.& pause& exit /b 1)
echo.
echo BASARILI: installer_output\Okul360_Tek_Kurulum_25_8_5_TEST.exe
echo Bu paket test kurulumudur; varsayilan klasor C:\Okul360_25_8_2_Test.
pause
exit /b 0
