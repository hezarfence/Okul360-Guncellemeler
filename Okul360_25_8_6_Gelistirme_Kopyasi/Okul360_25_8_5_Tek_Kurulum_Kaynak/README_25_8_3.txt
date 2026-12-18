OKUL360 25.8.3 – DÜZELTME PAKETİ

Bu kaynak paketi 25.8.2 test kaynağı üzerine hazırlanmıştır.

DÜZELTMELER
- Oturum kapatma API yolu eklendi; çıkış yapınca oturum ve tarayıcı çerezi temizlenir.
- Okul kimlik bilgileri ve logo için kaydetme API yolu eklendi. Düzenleme yetkisi idareyle sınırlandırıldı.
- Öğretmen kullanıcılarına Sabahçı/Öğlenci vardiyası atanabilir; personel ekranına alan eklendi.
- Öğrencilerin Sabahçı/Öğlenci anons grubu kaydı için API yolu eklendi; anons ekranındaki mevcut grup seçimi artık kaydedilir.
- Son toplu öğrenci aktarımını geri alma eklendi. Yalnızca son aktarımda eklenen ve sonradan devam/gözlem/form/belge/çağrı kaydı bağlanmamış öğrenciler geri alınır.
- Üst menüye sürüm denetimi eklendi. İnternet güncelleme sunucusu henüz tanımlı olmadığından sürüm bilgisi ve USB güncelleme durumu açıkça gösterilir; otomatik indirme/kurulum iddiası yoktur.
- Sınıf kaydetme POST yolu korunmuştur.

TEST
- Python sözdizimi: py_compile
- Ön yüz JavaScript: node --check
- API entegrasyon testi: login/logout, okul bilgisi kaydet/oku, sınıf oluşturma, öğrenci grubu kaydet/oku, öğretmen vardiyası kaydet/oku, sürüm denetimi ve son aktarım geri alma.

KURULUM
Windows bilgisayarda önce BUILD_OKUL360_VE_ANONS.bat, sonra BUILD_KURULUM_EXE.bat çalıştırılır. Çıktı: installer_output\Okul360_Tek_Kurulum_25_8_3_TEST.exe. Bu hâlâ ayrı test klasörüne kurulan test paketidir; okulun 25.7 ana kurulumunu güncellemez.
