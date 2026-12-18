#define MyAppName "Okul360"
#define MyAppVersion "25.8.5"
#define MyAppPublisher "Okul360"

[Setup]
AppId={{D2C5F1A8-9B43-4D80-A5B6-258500000001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=C:\Okul360_25_8_5_Test
DefaultGroupName=Okul360
DisableProgramGroupPage=yes
OutputDir=installer_output
OutputBaseFilename=Okul360_Tek_Kurulum_25_8_5_TEST
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
UninstallDisplayName=Okul360

[Tasks]
Name: "server"; Description: "Ana sunucu bilgisayarı (Okul360 + ortak veritabanı)"; GroupDescription: "Bu bilgisayarın görevi:"; Flags: exclusive
Name: "classroom"; Description: "Sınıf bilgisayarı (anons alıcısı ve otomatik başlatma)"; GroupDescription: "Bu bilgisayarın görevi:"; Flags: exclusive unchecked
Name: "duty"; Description: "Görevli bilgisayarı (görevli ekranı kısayolu)"; GroupDescription: "Bu bilgisayarın görevi:"; Flags: exclusive unchecked

[Dirs]
Name: "{app}\data"; Permissions: users-modify; Tasks: server; Flags: uninsneveruninstall
Name: "{app}\backups"; Permissions: users-modify; Tasks: server; Flags: uninsneveruninstall
Name: "{app}\AnonsAlicisi"; Tasks: classroom
Name: "{app}\Gorevli"; Tasks: duty

[Files]
; SUNUCU: Uygulama dosyalari. data ve backups icerigi bu kurulum paketine dahil degildir.
Source: "app.py"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "static\*"; DestDir: "{app}\static"; Flags: ignoreversion recursesubdirs createallsubdirs; Tasks: server
Source: "dist\Okul360\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Tasks: server
Source: "BASLAT_OKUL360.bat"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "YEDEK_AL.bat"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "YEDEK_AL.py"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "SUNUCU_GUVENLIK_IZNI.bat"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "README_KURULUM.txt"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server
Source: "SURUM_NOTLARI.txt"; DestDir: "{app}"; Flags: ignoreversion; Tasks: server

; SINIF: Yalnizca sinif anons alicisi kurulur. Ayri sinif bilgisayarinda sunucu kurulmaz.
Source: "dist\Okul360_Anons_Alicisi.exe"; DestDir: "{app}\AnonsAlicisi"; Flags: ignoreversion; Tasks: classroom

; GOREVLI: Sunucu adresini soran, tarayicida gorevli ekranini acan baslatici.
Source: "GOREVLI_EKRANI.bat"; DestDir: "{app}\Gorevli"; Flags: ignoreversion; Tasks: duty

[Icons]
Name: "{autoprograms}\Okul360"; Filename: "{app}\BASLAT_OKUL360.bat"; Tasks: server
Name: "{autodesktop}\Okul360"; Filename: "{app}\BASLAT_OKUL360.bat"; Tasks: server
Name: "{userstartup}\Okul360 Sunucusu"; Filename: "{app}\Okul360.exe"; WorkingDir: "{app}"; Flags: runminimized; Tasks: server
Name: "{autoprograms}\Okul360 Anons Alıcısı"; Filename: "{app}\AnonsAlicisi\Okul360_Anons_Alicisi.exe"; WorkingDir: "{app}\AnonsAlicisi"; Tasks: classroom
Name: "{autodesktop}\Okul360 Anons Alıcısı"; Filename: "{app}\AnonsAlicisi\Okul360_Anons_Alicisi.exe"; WorkingDir: "{app}\AnonsAlicisi"; Tasks: classroom
Name: "{userstartup}\Okul360 Anons Alıcısı"; Filename: "{app}\AnonsAlicisi\Okul360_Anons_Alicisi.exe"; WorkingDir: "{app}\AnonsAlicisi"; Tasks: classroom
Name: "{autoprograms}\Okul360 Görevli Ekranı"; Filename: "{app}\Gorevli\GOREVLI_EKRANI.bat"; Tasks: duty
Name: "{autodesktop}\Okul360 Görevli Ekranı"; Filename: "{app}\Gorevli\GOREVLI_EKRANI.bat"; Tasks: duty

[Run]
Filename: "{cmd}"; Parameters: "/C ""{app}\SUNUCU_GUVENLIK_IZNI.bat"""; Description: "Okul yerel ağı için sunucu bağlantı izinlerini ekle"; Flags: postinstall skipifsilent runhidden; Tasks: server
Filename: "{app}\Okul360.exe"; Description: "Okul360 sunucusunu şimdi başlat"; Flags: postinstall nowait skipifsilent; Tasks: server
Filename: "{app}\AnonsAlicisi\Okul360_Anons_Alicisi.exe"; Description: "Sınıf anons alıcısını şimdi başlat"; Flags: postinstall nowait skipifsilent; Tasks: classroom
Filename: "{cmd}"; Parameters: "/C ""{app}\Gorevli\GOREVLI_EKRANI.bat"""; Description: "Görevli ekranını şimdi aç"; Flags: postinstall skipifsilent; Tasks: duty
