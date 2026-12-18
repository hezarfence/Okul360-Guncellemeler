@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Okul360 - Yerel Ag Kurulumu
echo ----------------------------
if exist Okul360.exe (
  echo Tasınabilir Okul360 EXE bulundu. Bu bilgisayarda Python kurulu olmasi gerekmez.
  echo BASLAT_OKUL360.bat ile sunucuyu baslatabilirsiniz.
  pause
  exit /b 0
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 --version
  echo.
  echo Python bulundu. Ek Python paketi gerekmiyor.
  echo BASLAT_OKUL360.bat dosyasini calistirarak sunucuyu baslatabilirsiniz.
  pause
  exit /b 0
)
where python >nul 2>nul
if %errorlevel%==0 (
  python --version
  echo.
  echo Python bulundu. Ek Python paketi gerekmiyor.
  echo BASLAT_OKUL360.bat dosyasini calistirarak sunucuyu baslatabilirsiniz.
  pause
  exit /b 0
)
echo Python 3.10 veya ustu bulunamadi.
echo Python kurulumunu tamamladiktan sonra bu dosyayi yeniden calistirin.
pause
