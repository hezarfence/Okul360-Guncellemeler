# Okul360 25.7 – Okul Öncesi Yerel Ağ Yönetim Sistemi

Bu paket, mevcut Okul360 25.6 projesinin devamıdır; uygulama sıfırdan yazılmamıştır. Mevcut öğrenci, veli, personel, eğitim, anons ve SQLite altyapısı korunarak anons cihaz keşfi ve Ziyaretçi Yönetimi eklenmiştir.

## Bu sürümde

- Sınıf anons alıcısı sabit IP kullanmaz; önce UDP 8766 üzerinden sunucuyu keşfeder, bulamazsa manuel adres ister.
- Her sınıf bilgisayarında kalıcı cihaz kimliği bulunur. Alıcı sunucuya cihaz varlığı/heartbeat bildirir.
- Yönetim ekranı keşfedilen bilgisayarları, IP adresini ve çevrimiçi durumunu gösterir; bilgisayar sınıfla eşleştirilebilir.
- Mevcut cihaz token sistemi korunur; eşleştirme kodu tek kullanımlıdır ve token yalnızca eşleşmiş cihazda anons erişimi sağlar.
- Ayrı Ziyaretçi Yönetimi bölümü eklendi: ziyaretçi adı, neden, personel seçimi, otomatik giriş/çıkış saati, personel yanıtı ve tarih aralığı raporu.
- Personel ekranı açıkken bildirimler düzenli sorgulamayla ekran içinde gösterilir. Tarayıcı bildirimi izni ayrıca verilebilir.

## Windows kurulum EXE'si oluşturma

Windows 10/11 x64 bilgisayarda:

1. Python 3.13 (64 bit) ve Inno Setup 7.1.1 kurulu olmalıdır.
2. Önce `BUILD_OKUL360_VE_ANONS.bat` dosyasını çalıştırın. Bu işlem güncel sunucu ve anons alıcısı EXE'lerini yeniden oluşturur.
3. İşlem başarılıysa `dist\OKUL360_25_7_BUILD_OK.txt` oluşur.
4. Ardından `BUILD_KURULUM_EXE.bat` dosyasını çalıştırın.
5. Kurulum dosyası `installer_output\Okul360_Tek_Kurulum_25_7.exe` konumunda oluşur.

Inno Setup 7.1.1 derleyicisi bulunamazsa `Okul360_Kurulum.iss` dosyasını Inno Setup Compiler ile açıp **Compile** seçeneğini kullanabilirsiniz. Önce EXE derleme adımının tamamlanmış olması gerekir.

## Kurulum seçenekleri

- **Ana sunucu:** Ana uygulama ve ortak veritabanı.
- **Sınıf bilgisayarı:** Yalnızca anons alıcısı; Windows kullanıcı oturumu açıldığında otomatik başlatma.
- **Görevli bilgisayarı:** Görevli ekranı kısayolu.

Müdür ve müdür yardımcısı bilgisayarlarına anons alıcısı kurulması gerekmez.

## Veritabanı ve eski kurulum güvenliği

- Inno hedefi `C:\Okul360_Yeni` olarak kalır. Eski `C:\Okul360` klasörünü kurulumdan önce/sonra silmeyin ve üzerine yazmayın.
- Paket içinde okulun gerçek `data\okul360.db` dosyası bulunmaz.
- Yeni ziyaretçi ve cihaz keşif tabloları uygulama ilk açıldığında güvenli `CREATE TABLE IF NOT EXISTS` geçişleriyle eklenir.
- Mevcut tablolar ve kayıtlar silinmez. Güncellemeden önce ana sunucuda `YEDEK_AL.bat` çalıştırın.
- Sınıf alıcısı kimliği ve token ayarları `%APPDATA%\Okul360Anons\config.json` altında tutulur.

## Yerel ağ ve bildirim sınırları

- Sunucu HTTP: TCP 8765.
- Otomatik keşif: UDP 8766 (aynı yerel ağ/yayın alanı).
- Farklı alt ağ, VLAN veya Wi-Fi istemci izolasyonunda UDP yayını geçmeyebilir; bu durumda sunucu adresini manuel girin ve güvenlik duvarı/ağ ayarlarını kontrol edin.
- Ziyaretçi personel bildirimleri Okul360 tarayıcı ekranı açıkken 12 saniyede bir sorgulanır ve uygulama içinde görünür.
- Tarayıcı bildirimi için kullanıcı izni ve güvenli bağlam (genellikle HTTPS) gerekir. Okul içi HTTP IP adreslerinde tarayıcı bildirimi engellenebilir; ekran içi bildirim çalışmaya devam eder.
- Tarayıcı/uygulama kapalıyken veya bilgisayar uyku durumundayken bu sürüm bildirim garantisi vermez. Arka plan push servisi bu pakete dahil değildir.

## Gerçek okul testi

Bu çalışma ortamında Windows EXE derlemesi ve Inno Setup Compiler çalıştırılamaz. Windows bilgisayarda iki BAT adımı tamamlanmalı; ardından kurulum önce test bilgisayarında denenmelidir. Gerçek okul ağında otomatik keşif, anons, ziyaretçi bildirimi ve yazıcı/izin davranışları ayrıca doğrulanmalıdır.
