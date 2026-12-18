OKUL360 25.2 - ÖNCE BU DOSYAYI OKUYUN

Bu paket, 25.1 kaynak paketindeki önemli derleme sorununu giderir. 25.1 paketinde kaynak kod yeni olsa da içindeki dist\Okul360\Okul360.exe daha eskiydi. Inno Setup, o eski EXE'yi kurulumun içine alabiliyordu. Bu nedenle arayüz yeni görünse bile sunucu eski API koduyla çalışabiliyordu.

BU PAKETTE ESKİ SUNUCU EXE'Sİ BİLİNÇLİ OLARAK YOKTUR.
Yeni EXE'ler Windows bilgisayarda kaynak koddan üretilecektir.

YAPILACAK TEK İŞLEM:
1. ZIP dosyasını Windows'ta yeni ve boş bir klasöre tamamen çıkarın.
2. Inno Setup 7 ve Python 3.13 kurulu olsun.
3. BUILD_KURULUM_EXE.bat dosyasına çift tıklayın.
4. Bu tek betik önce Okul360 sunucusunu ve anons alıcısını yeniden derler; sonra Inno Setup ile 25.2 kurulumunu oluşturur.
5. Sonuç: installer_output\Okul360_Tek_Kurulum_25_2.exe

ÖNEMLİ:
- Kurulumdan önce sunucuyu kapatın ve YEDEK_AL.bat çalıştırın.
- Mevcut C:\Okul360\data\okul360.db dosyasını silmeyin.
- Kurulumda mevcut C:\Okul360 konumunu kullanın.
- Okul verileri bu kaynak paketine dahil değildir ve dahil edilmemelidir.
- Bu ortamda Windows EXE derlemesi/okul bilgisayarında saha testi yapılmadı. Kaynak Python ve JavaScript sözdizimi kontrolleri başarılıdır.
