@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Okul360 - Tam veritabani ve dosya yedegi
echo.
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 YEDEK_AL_TAM.py
) else (
  python YEDEK_AL_TAM.py
)
if errorlevel 1 (
  echo.
  echo YEDEKLEME BASARISIZ. Yukaridaki hata mesajini kontrol edin.
) else (
  echo.
  echo Yedek backups klasorune kaydedildi.
)
pause
