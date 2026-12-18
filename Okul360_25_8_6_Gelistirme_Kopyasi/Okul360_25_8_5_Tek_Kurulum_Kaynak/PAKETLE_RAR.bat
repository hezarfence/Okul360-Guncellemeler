@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "WINRAR="
if exist "%ProgramFiles%\WinRAR\WinRAR.exe" set "WINRAR=%ProgramFiles%\WinRAR\WinRAR.exe"
if not defined WINRAR if exist "%ProgramFiles(x86)%\WinRAR\WinRAR.exe" set "WINRAR=%ProgramFiles(x86)%\WinRAR\WinRAR.exe"
if not defined WINRAR (
  echo WinRAR bulunamadi. WinRAR kurun veya bu klasoru ZIP olarak arsivleyin.
  pause
  exit /b 1
)
"%WINRAR%" a -r -ep1 "%~dp0..\Okul360_25_7_Kaynak_Paketi.rar" "%~dp0*"
if errorlevel 1 (
  echo RAR arsivi olusturulamadi.
  pause
  exit /b 1
)
echo Olusturuldu: ..\Okul360_25_7_Kaynak_Paketi.rar
pause
