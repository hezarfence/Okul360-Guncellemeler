@echo off
chcp 65001 >nul
net session >nul 2>&1
if not "%errorlevel%"=="0" (
  echo Bu dosya sunucu bilgisayarinda yonetici izniyle calistirilmalidir.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
netsh advfirewall firewall delete rule name="Okul360 Anons Sunucu Kesif UDP 8766" >nul 2>&1
netsh advfirewall firewall add rule name="Okul360 Anons Sunucu Kesif UDP 8766" dir=in action=allow protocol=UDP localport=8766 profile=private,domain
if errorlevel 1 (
 echo Guvenlik duvari kurali eklenemedi.
 pause
 exit /b 1
)
echo Otomatik sunucu bulma icin UDP 8766 izni eklendi.
echo TCP 8765 mevcut Okul360 sunucu erisim izni de acik olmalidir.
pause
