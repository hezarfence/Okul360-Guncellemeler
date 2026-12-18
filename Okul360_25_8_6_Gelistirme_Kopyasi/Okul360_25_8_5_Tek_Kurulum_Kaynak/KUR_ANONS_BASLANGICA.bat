@echo off
chcp 65001 >nul
set "EXE=%~dp0Okul360_Anons_Alicisi.exe"
if not exist "%EXE%" set "EXE=%~dp0dist\Okul360_Anons_Alicisi.exe"
if not exist "%EXE%" (
 echo Okul360_Anons_Alicisi.exe bulunamadi.
 echo EXE dosyasini bu BAT dosyasinin yanina kopyalayin.
 pause
 exit /b 1
)
set "OKUL360_EXE=%EXE%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$w=New-Object -ComObject WScript.Shell; $p=[Environment]::GetFolderPath('Startup'); $s=$w.CreateShortcut((Join-Path $p 'Okul360 Anons Alicisi.lnk')); $s.TargetPath=$env:OKUL360_EXE; $s.WorkingDirectory=(Split-Path $env:OKUL360_EXE); $s.Save()"
if errorlevel 1 (echo Windows baslangicina eklenemedi.& pause& exit /b 1)
echo Anons Alicisi Windows oturum acilisinda otomatik baslayacak.
start "" "%EXE%"
pause
