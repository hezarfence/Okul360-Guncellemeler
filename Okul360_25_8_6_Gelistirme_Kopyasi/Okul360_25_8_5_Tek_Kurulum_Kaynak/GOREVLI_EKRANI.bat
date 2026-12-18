@echo off
chcp 65001 >nul
setlocal
set "CFG=%APPDATA%\Okul360"
set "FILE=%CFG%\gorevli_sunucu.txt"
set "CHANGE="
if exist "%FILE%" set /p SERVER_URL=<"%FILE%"
if not defined SERVER_URL set "SERVER_URL="
echo Okul360 - Gorevli Ekrani
echo ------------------------
if defined SERVER_URL (
  echo Kayitli sunucu: %SERVER_URL%
  set /p CHANGE=Sunucu adresini degistirmek icin yeni adres girin, ayniysa Enter: 
) else (
  set /p SERVER_URL=Sunucu adresini girin (or. http://192.168.1.10:8765): 
)
if defined CHANGE if not "%CHANGE%"=="" set "SERVER_URL=%CHANGE%"
if not defined SERVER_URL (
  echo Sunucu adresi girilmedi.
  pause
  exit /b 1
)
if /i not "%SERVER_URL:~0,7%"=="http://" if /i not "%SERVER_URL:~0,8%"=="https://" (
  echo Adres http:// veya https:// ile baslamali.
  pause
  exit /b 1
)
if not exist "%CFG%" mkdir "%CFG%"
>"%FILE%" echo %SERVER_URL%
start "" "%SERVER_URL%"
endlocal
