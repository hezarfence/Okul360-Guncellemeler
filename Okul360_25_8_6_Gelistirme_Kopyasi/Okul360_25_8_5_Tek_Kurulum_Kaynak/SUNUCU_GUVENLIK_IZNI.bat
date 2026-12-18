@echo off
chcp 65001 >nul
netsh advfirewall firewall delete rule name="Okul360 Sunucu TCP 8765" >nul 2>&1
netsh advfirewall firewall delete rule name="Okul360 Anons Kesif UDP 8766" >nul 2>&1
netsh advfirewall firewall add rule name="Okul360 Sunucu TCP 8765" dir=in action=allow protocol=TCP localport=8765 profile=private,domain
if errorlevel 1 exit /b 1
netsh advfirewall firewall add rule name="Okul360 Anons Kesif UDP 8766" dir=in action=allow protocol=UDP localport=8766 profile=private,domain
if errorlevel 1 exit /b 1
echo Okul360 icin TCP 8765 ve UDP 8766 izinleri eklendi.
exit /b 0
