OKUL360 25.8.5 - YEDEKLEME ARAÇLARI

1) Uygulama içindeki Yönetim ve Güvenlik > Otomatik Yedekleme ekranı:
   - 25.8.5 kaynak kodunda zamanlayıcı zaten vardır.
   - İlk kurulumda otomatik yedekleme açık, aralık 24 saat ve saklama adedi 30 olarak ayarlanır.
   - Sunucu uygulaması çalıştığı sürece zamanlayıcı kontrol eder ve tam ZIP yedeği üretir.
   - Ayarlar ekranından aralık ve saklama sayısı değiştirilebilir.

2) YEDEK_AL_TAM.bat:
   - Sunucu bilgisayarında, kurulu Okul360 ana klasörüne kopyalayın.
   - YEDEK_AL_TAM.py ve YEDEK_AL_TAM.bat dosyaları aynı klasördeki YEDEKLEME klasöründe duruyorsa, bu BAT'i doğrudan bu klasörden çalıştırmayın.
   - Kullanım kolaylığı için iki dosyayı Okul360 ana klasörüne kopyalayıp oradan çalıştırın.
   - Yedek data/okul360.db ve varsa data altındaki ek dosyaları, uploads, documents, photos, files klasörlerini içerir.
   - Son 30 adet okul360_tam_*.zip dosyası tutulur.

ÖNEMLİ: Yedekler öğrenci ve veli kişisel verileri içerir. USB'yi güvenli yerde saklayın; herkese açık bilgisayarlarda bırakmayın.
