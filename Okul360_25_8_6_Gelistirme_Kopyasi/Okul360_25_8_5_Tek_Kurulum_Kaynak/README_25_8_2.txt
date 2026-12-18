OKUL360 25.8.2 – GELİŞTİRME KAYNAK PAKETİ

Bu paket, teslim edilen 25.8.1 kaynak paketi temel alınarak hazırlanmıştır.

YENİ EKLENTİLER
1) Toplu öğrenci içe aktarma
- Excel (.xlsx) ve Word (.docx) yükleme.
- Boş Excel ve Word şablonları arayüzden indirilebilir.
- Ad ve soyad zorunludur; sınıf adı mevcut sınıf adıyla eşleşirse sınıfa bağlanır.
- Aynı okul numarası tekrar gelirse kayıt atlanır.
- Aktarım sonucu oluşturulan/atlanan kayıt sayısını ve eşleşmeyen sınıf adlarını bildirir.
- PDF/OCR yoktur.

2) Ortak belge arşivi
- İdare PDF, Word, Excel ve diğer dosyaları kategori/açıklamayla yükleyebilir.
- Öğretmenler ve idare arşivi görüntüleyip indirebilir.
- Dosyalar okul veritabanı klasörünün altındaki data/shared_files dizininde tutulur.

3) Öğretmen–idare dosya akışı
- Öğretmen idareye konu, mesaj ve 12 MB'a kadar ek dosya gönderebilir.
- İdare gelen mesajları görüntüleyebilir ve yanıtlayabilir.
- Gönderen öğretmen kendi gönderisini ve idare yanıtını görüntüleyebilir.
- Ekler data/staff_messages altında tutulur.

4) Doğal Türkçe anons sesi seçimi
- Tarayıcı/Windows konuşma sentezinde bulunan Türkçe sesler listelenir.
- Seçim anonsu çalan bilgisayarda yerel olarak saklanır.
- Öğrenci anonsu ve tekrar anonsunda seçilen ses kullanılır.
- Mevcut cihazda Türkçe ses yoksa tarayıcının varsayılan sesine geri döner. Daha doğal ses için Windows Türkçe konuşma sesinin kurulu olması gerekir.

KURULUM / DERLEME
1. Paketi yeni klasöre çıkarın.
2. Python 3.11 veya üstünü kurun.
3. pip install -r requirements-build.txt
4. BUILD_OKUL360_VE_ANONS.bat ve ardından BUILD_KURULUM_EXE.bat çalıştırın.

ÖNEMLİ
- Bu bir kaynak pakettir; derlenmiş kurulum EXE'si değildir.
- Önceki veritabanı korunacak şekilde yeni tablolar eklemeli olarak oluşturulur.
- Yeni özelliklerin canlı okul ağı, gerçek kullanıcı rolleri ve Windows EXE kurulumuyla son kabul testi henüz yapılmamıştır.
- İlk kullanım öncesi tam yedek alın; özellikle Excel/Word içe aktarmayı önce kopya veritabanında deneyin.
- Yüklenen dosya istekleri 15 MB gövde sınırına tabidir; ek dosyalar için 12 MB uygulama sınırı vardır.
