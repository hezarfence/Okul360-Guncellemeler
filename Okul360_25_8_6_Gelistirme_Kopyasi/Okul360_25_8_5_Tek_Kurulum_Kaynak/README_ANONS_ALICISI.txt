OKUL360 25.7 ANONS ALICISI

- Sabit sunucu IP adresi kaldırıldı.
- İlk olarak UDP 8766 otomatik keşif denenir; sunucu bulunamazsa manuel adres girişi açılır.
- Her Windows bilgisayarında kalıcı device_uid üretilir ve %APPDATA%\\Okul360Anons\\config.json içinde korunur.
- Eşleşmemiş alıcı, sunucuya cihaz varlığı bildirimi gönderir; bu bildirim anons alma yetkisi vermez.
- Yönetim > Sınıflar > Sınıf bilgisayarlarını eşleştir ekranında keşfedilen cihaz görünür.
- Yönetici cihazı bir sınıfa bağlayıp tek kullanımlık kod üretir. Kod yalnızca o cihaz kimliğiyle kullanılabilir.
- Eşleştirme sonrasında mevcut token sistemi kullanılır; eşleşmeyen cihaz anons alamaz.
- Eşleşmiş alıcı 15 saniyede bir heartbeat gönderir. Yönetim ekranında IP ve çevrimiçi/çevrimdışı durumu gösterilir.
- Inno Setup sınıf bilgisayarı görevinde Windows Başlangıç klasörüne otomatik çalıştırma kısayolu ekler.

Ağ sınırları:
UDP yayın keşfi aynı yerel ağ/yayın alanında çalışır. Farklı VLAN/alt ağ ve Wi-Fi istemci izolasyonunda manuel sunucu adresi ve ağ ayarı gerekebilir.

Güvenlik:
Cihaz varlığı bildirimi yalnızca keşif içindir. Anons API'si token olmadan çağrı alamaz. Eşleştirme kodunu yalnızca hedef sınıf bilgisayarında kullanın.
