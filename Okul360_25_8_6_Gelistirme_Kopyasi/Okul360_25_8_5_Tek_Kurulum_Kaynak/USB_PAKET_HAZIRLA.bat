@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 USB_PAKET_HAZIRLA.py) else (python USB_PAKET_HAZIRLA.py)
if errorlevel 1 pause
