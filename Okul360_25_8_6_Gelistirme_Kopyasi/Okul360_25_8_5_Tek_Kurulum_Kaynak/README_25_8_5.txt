# Okul360 25.8.5 – Tek tıkla Windows derleme paketi

Bu paket, yüklenen Okul360 25.8.3 düzeltme kaynakları temel alınarak hazırlanmıştır.

## Bu pakette yapılan düzeltmeler
- Eski SQLite veritabanlarında `students.classroom_id` eksik olduğunda açılışta çökme hatası giderildi. Eksik `classroom_id` alanları students/users tablolarına, `teacher_id` alanı classrooms tablosuna kayıtları silmeden eklenir.
- Sabahçı/öğlenci öğrenci grubu ve öğretmen vardiyası API/ekranları korunmuştur.
- Çıkış yapma, okul bilgileri kaydetme, sınıf kaydetme ve son öğrenci aktarımını güvenli geri alma özellikleri korunmuştur.
- Tek Windows BAT dosyası Python/PyInstaller derlemesini ve Inno Setup kurulum EXE'si üretimini arka arkaya yapar.
- Ana sunucu ve sınıf alıcısı için Windows oturum açılışında otomatik başlatma kısayolları tanımlanır.
- Otomatik sınıf alıcısı keşfi UDP 8766, uygulama TCP 8765 kullanır.

## Derleme
Windows 10/11 x64 bilgisayarda Python 3.11+ ve Inno Setup 7.1.1 kurulu olmalıdır.
`TEK_TIKLA_DERLE.bat` dosyasına çift tıklayın. Derleme sonunda:
`installer_output\Okul360_Tek_Kurulum_25_8_5_TEST.exe`

Kurulum varsayılan olarak `C:\Okul360_25_8_5_Test` klasörüne yapılır. Eski `C:\Okul360` klasörünü değiştirmez. Kurulumda bilgisayar rolünü seçin: ana sunucu, sınıf alıcısı veya görevli bilgisayarı.

## Önemli sınırlar
- Bu paket Windows'ta henüz derlenip gerçek okul ağında test edilmedi. Burada Python sözdizimi ve API testleri yapılabilir; Windows EXE/installer derlemesi kullanıcı bilgisayarında yapılmalıdır.
- Otomatik keşif aynı yerel ağ/yayın alanında çalışır; farklı VLAN veya istemci izolasyonu olan ağlarda manuel sunucu adresi gerekebilir.
- USB güncelleme algılama/kurma ve yönlendirici USB paylaşımı bu pakette tamamlanmış özellikler değildir.
- Bu test paketi okulun üretim bilgisayarına kurulacak nihai sürüm olarak değerlendirilmemelidir.


## USB güncelleme ve tam yedek araçları (ek paket)
- USB_GUNCELLE.bat: USB ZIP güncellemesini seçtirir, güncelleme öncesi tam yedek alır ve uygulama dosyalarını uygular.
- USB_PAKET_HAZIRLA.bat: Yeni Windows derleme klasöründen USB güncelleme ZIP'i üretir.
- YEDEK_AL.bat / YEDEK_AL.py: Tam yedek alır; veritabanı ve kullanıcı dosyalarını ZIP'e ekler.
- Otomatik yedekleme: Uygulamanın kendi 24 saatlik zamanlayıcısı korunmuştur; yönetim ekranından değiştirilebilir.
Ayrıntılar: USB_GUNCELLEME_KILAVUZU.txt


25.8.6-dev geliştirme kopyası için GELISTIRME_25_8_6_DEV_NOTLARI.txt dosyasını okuyun. Bu paket nihai kurulum değildir.
