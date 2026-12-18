@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist data mkdir data
if exist Okul360.exe (
  start "Okul360 Sunucusu" "%~dp0Okul360.exe"
  goto :eof
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 app.py
) else (
  where python >nul 2>nul
  if %errorlevel%==0 (
    python app.py
  ) else (
    echo Python bulunamadi. Python 3.10 veya ustunu yukleyin.
    pause
  )
)
