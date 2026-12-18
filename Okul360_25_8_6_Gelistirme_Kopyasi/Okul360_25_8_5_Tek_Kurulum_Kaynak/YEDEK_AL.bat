@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 YEDEK_AL.py) else (python YEDEK_AL.py)
if errorlevel 1 (
  echo Yedekleme basarisiz.
) else (
  echo Tam yedek backups klasorune kaydedildi.
)
pause
