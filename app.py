#!/usr/bin/env python3
# Okul360 - LAN edition. Python standard library only.
import os, sys, json, sqlite3, hashlib, secrets, hmac, time, datetime, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
from pathlib import Path

BASE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
DB = BASE / "data" / "okul360.db"
HOST = os.environ.get("OKUL360_HOST", "0.0.0.0")
PORT = int(os.environ.get("OKUL360_PORT", "8765"))
SESSIONS = {}
LOCK = threading.RLock()
ROLES = {
 "admin": ["*"],
 "principal": ["dashboard","students","guardians","classrooms","attendance","observations","forms","documents","users","reports"],
 "vice_principal": ["dashboard","students","guardians","classrooms","attendance","observations","forms","documents","reports"],
 "teacher": ["dashboard","students_read","guardians_read","classrooms_read","attendance_own","observations_own","forms_own","documents_own","reports_own"],
 "announcer": ["announcements","call_screen"],
 "parent": ["parent_portal"]
}
ROLE_NAMES = {"admin":"Sistem yöneticisi","principal":"Müdür","vice_principal":"Müdür yardımcısı","teacher":"Öğretmen","announcer":"Anons görevlisi","parent":"Veli"}

def db():
    c=sqlite3.connect(DB, timeout=20)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def stamp(): return datetime.datetime.now().isoformat(timespec="seconds")
def pw_hash(pw, salt=None):
    salt = salt or secrets.token_bytes(16)
    return salt.hex()+":"+hashlib.pbkdf2_hmac("sha256",pw.encode(),salt,240000).hex()
def pw_ok(pw, stored):
    try:
        s,h=stored.split(":")
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(s),240000).hex(),h)
    except Exception: return False

def init():
    DB.parent.mkdir(exist_ok=True)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, full_name TEXT NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL, classroom_id INTEGER, active INTEGER DEFAULT 1, created_at TEXT);
        CREATE TABLE IF NOT EXISTS classrooms(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, age_group TEXT DEFAULT '', teacher_id INTEGER, active INTEGER DEFAULT 1, created_at TEXT);
        CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, school_no TEXT UNIQUE, first_name TEXT NOT NULL, last_name TEXT NOT NULL, birth_date TEXT, gender TEXT, classroom_id INTEGER, start_date TEXT, status TEXT DEFAULT 'Aktif', notes TEXT DEFAULT '', created_at TEXT, updated_at TEXT, tc_no TEXT DEFAULT '', education_year TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS guardians(id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, relation TEXT, phone TEXT, email TEXT, address TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS student_guardians(student_id INTEGER, guardian_id INTEGER, PRIMARY KEY(student_id,guardian_id), FOREIGN KEY(student_id) REFERENCES students(id), FOREIGN KEY(guardian_id) REFERENCES guardians(id));
        CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, day TEXT NOT NULL, status TEXT NOT NULL, note TEXT DEFAULT '', entered_by INTEGER, created_at TEXT, UNIQUE(student_id,day), FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, day TEXT NOT NULL, area TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL, next_step TEXT DEFAULT '', entered_by INTEGER, created_at TEXT, FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS forms(id INTEGER PRIMARY KEY, student_id INTEGER, form_type TEXT NOT NULL, day TEXT NOT NULL, title TEXT NOT NULL, payload TEXT NOT NULL, created_by INTEGER, created_at TEXT, FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, student_id INTEGER, doc_type TEXT NOT NULL, day TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, created_by INTEGER, created_at TEXT, FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, user_id INTEGER, action TEXT, entity TEXT, entity_id INTEGER, at TEXT);
        CREATE TABLE IF NOT EXISTS development_reports(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, period_start TEXT NOT NULL, period_end TEXT NOT NULL, summary TEXT NOT NULL, strengths TEXT DEFAULT '', support_plan TEXT DEFAULT '', created_by INTEGER, created_at TEXT, status TEXT DEFAULT 'Taslak', FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS document_templates(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, title TEXT NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY, entity_type TEXT NOT NULL, entity_id INTEGER NOT NULL, requested_by INTEGER, approver_id INTEGER, approver_name TEXT, decision TEXT NOT NULL, note TEXT DEFAULT '', decided_at TEXT, created_at TEXT);
        CREATE TABLE IF NOT EXISTS guardian_consents(id INTEGER PRIMARY KEY, guardian_id INTEGER NOT NULL, purpose TEXT NOT NULL, status TEXT NOT NULL, detail TEXT DEFAULT '', recorded_by INTEGER, recorded_at TEXT, FOREIGN KEY(guardian_id) REFERENCES guardians(id));
        CREATE TABLE IF NOT EXISTS kvkk_requests(id INTEGER PRIMARY KEY, guardian_id INTEGER, student_id INTEGER, request_type TEXT NOT NULL, detail TEXT DEFAULT '', status TEXT DEFAULT 'Yeni', created_at TEXT, handled_by INTEGER, handled_at TEXT);
        CREATE TABLE IF NOT EXISTS backup_settings(id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER DEFAULT 0, interval_hours INTEGER DEFAULT 24, keep_count INTEGER DEFAULT 30, last_run TEXT);
        CREATE TABLE IF NOT EXISTS security_events(id INTEGER PRIMARY KEY, user_id INTEGER, event TEXT NOT NULL, detail TEXT DEFAULT '', ip TEXT, at TEXT);
        CREATE TABLE IF NOT EXISTS staff_profiles(user_id INTEGER PRIMARY KEY, phone TEXT DEFAULT '', email TEXT DEFAULT '', address TEXT DEFAULT '', title TEXT DEFAULT '', branch TEXT DEFAULT '', emergency_contact TEXT DEFAULT '', education TEXT DEFAULT '', start_date TEXT DEFAULT '', personnel_no TEXT DEFAULT '', photo_data TEXT DEFAULT '', FOREIGN KEY(user_id) REFERENCES users(id));
        CREATE TABLE IF NOT EXISTS school_settings(id INTEGER PRIMARY KEY CHECK(id=1), school_name TEXT DEFAULT '', education_year TEXT DEFAULT '', logo_data TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS meetings(id INTEGER PRIMARY KEY, title TEXT NOT NULL, meeting_type TEXT DEFAULT 'Öğretmenler Kurulu', day TEXT NOT NULL, start_time TEXT DEFAULT '', location TEXT DEFAULT '', agenda TEXT DEFAULT '', minutes TEXT DEFAULT '', decisions TEXT DEFAULT '', attendees TEXT DEFAULT '', created_by INTEGER, created_at TEXT, updated_at TEXT);
        CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY, title TEXT NOT NULL, day TEXT NOT NULL, destination TEXT DEFAULT '', classroom_id INTEGER, purpose TEXT DEFAULT '', transport TEXT DEFAULT '', responsible TEXT DEFAULT '', notes TEXT DEFAULT '', created_by INTEGER, created_at TEXT);
        CREATE TABLE IF NOT EXISTS student_call_groups(student_id INTEGER PRIMARY KEY, session_name TEXT NOT NULL DEFAULT 'Sabahçı', updated_by INTEGER, updated_at TEXT, FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS student_calls(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, classroom_id INTEGER, created_by INTEGER, created_at TEXT, status TEXT DEFAULT 'Çağrılıyor', acknowledged_by INTEGER, acknowledged_at TEXT, FOREIGN KEY(student_id) REFERENCES students(id));
        CREATE TABLE IF NOT EXISTS classroom_devices(id INTEGER PRIMARY KEY, classroom_id INTEGER NOT NULL, device_name TEXT DEFAULT '', pairing_code TEXT UNIQUE NOT NULL, device_token TEXT UNIQUE, active INTEGER DEFAULT 1, created_at TEXT, last_seen TEXT, FOREIGN KEY(classroom_id) REFERENCES classrooms(id));
        """)
        # Safe additive migrations: preserve the existing database and records.
        cols={r[1] for r in c.execute('PRAGMA table_info(students)')}
        if 'photo_data' not in cols: c.execute('ALTER TABLE students ADD COLUMN photo_data TEXT')
        if 'extra_json' not in cols: c.execute("ALTER TABLE students ADD COLUMN extra_json TEXT DEFAULT '{}'")
        if 'tc_no' not in cols: c.execute("ALTER TABLE students ADD COLUMN tc_no TEXT DEFAULT ''")
        if 'education_year' not in cols: c.execute("ALTER TABLE students ADD COLUMN education_year TEXT DEFAULT ''")
        cols={r[1] for r in c.execute('PRAGMA table_info(users)')}
        if 'guardian_id' not in cols: c.execute('ALTER TABLE users ADD COLUMN guardian_id INTEGER')
        cols={r[1] for r in c.execute('PRAGMA table_info(guardians)')}
        if 'portal_enabled' not in cols: c.execute('ALTER TABLE guardians ADD COLUMN portal_enabled INTEGER DEFAULT 0')
        if 'portal_username' not in cols: c.execute('ALTER TABLE guardians ADD COLUMN portal_username TEXT')
        if 'portal_password' not in cols: c.execute('ALTER TABLE guardians ADD COLUMN portal_password TEXT')
        spcols={r[1] for r in c.execute('PRAGMA table_info(staff_profiles)')}
        for col in ('education','start_date','personnel_no','photo_data'):
            if col not in spcols: c.execute(f'ALTER TABLE staff_profiles ADD COLUMN {col} TEXT DEFAULT \'\'')
        c.execute("INSERT OR IGNORE INTO school_settings(id,school_name,education_year,logo_data) VALUES(1,'','2026-2027','')")
        c.execute("INSERT OR IGNORE INTO backup_settings(id,enabled,interval_hours,keep_count) VALUES(1,0,24,30)")
        seeds=[('PRESCHOOL_MEETING','Veli Görüşme Tutanağı','Görüşme','Tarih: {{tarih}}\nÖğrenci: {{ogrenci}}\nVeli: {{veli}}\nGörüşme konusu: {{konu}}\nGörüşme notları: {{notlar}}\nAlınan kararlar: {{kararlar}}\nİmza alanları: Öğretmen __________  Veli __________'),('PRESCHOOL_INFO','Öğrenci Bilgi Formu','Öğrenci','Öğrenci: {{ogrenci}}\nDoğum tarihi: {{dogum}}\nSınıf: {{sinif}}\nVeli: {{veli}}\nİletişim: {{telefon}}'),('PRESCHOOL_DELIVERY','Çocuk Teslim Yetkilendirme Formu','İzin','Öğrenci: {{ogrenci}}\nTeslim almaya yetkili kişi: {{yetkili}}\nYakınlık: {{yakinlik}}\nKimlik/iletişim kontrolü kurumca yapılır.\nVeli imzası: __________  Tarih: {{tarih}}'),('PRESCHOOL_OBSERVATION','Gelişim Gözlem Formu','Gelişim','Öğrenci: {{ogrenci}}\nTarih: {{tarih}}\nGelişim alanı: {{alan}}\nGözlem: {{gozlem}}\nSonraki destek planı: {{plan}}')]
        for row in seeds: c.execute('INSERT OR IGNORE INTO document_templates(code,title,category,body) VALUES(?,?,?,?)',row)
        c.execute("CREATE INDEX IF NOT EXISTS ix_students_class ON students(classroom_id)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_attendance_day ON attendance(day)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_forms_student ON forms(student_id)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_docs_student ON documents(student_id)")
        extra=[('PRESCHOOL_ANECTODAL','Anekdot Kayıt Formu','Gözlem','Öğrenci: {{ogrenci}}\nSınıf: {{sinif}}\nTarih ve saat: {{tarih}}\nEtkinlik / ortam: \nGözlenen davranış (yorum katmadan): \nÇocuğun sözleri: \nÖğretmen yorumu / değerlendirme: \nİzlenecek adım: \nÖğretmen: {{ogretmen}}'),('PRESCHOOL_OBS_SOCIAL','Sosyal-Duygusal Gözlem Formu','Gözlem','Öğrenci: {{ogrenci}}\nTarih: {{tarih}}\nAkran ilişkileri: \nDuygularını ifade etme: \nGrup etkinliğine katılım: \nÖz düzenleme: \nGözlem ve örnekler: \nDestek planı: \nÖğretmen: {{ogretmen}}'),('PRESCHOOL_OBS_LANGUAGE','Dil Gelişimi Gözlem Formu','Gözlem','Öğrenci: {{ogrenci}}\nTarih: {{tarih}}\nDinleme ve anlama: \nKendini ifade etme: \nKelime kullanımı: \nSes / anlatım gözlemi: \nÖrnekler: \nDestek planı: \nÖğretmen: {{ogretmen}}'),('PRESCHOOL_OBS_MOTOR','Motor Gelişim Gözlem Formu','Gözlem','Öğrenci: {{ogrenci}}\nTarih: {{tarih}}\nBüyük kas becerileri: \nKüçük kas becerileri: \nEl-göz koordinasyonu: \nGözlem ve örnekler: \nDestek planı: \nÖğretmen: {{ogretmen}}'),('PRESCHOOL_PARENT_MEETING','Veli Görüşme Formu','Görüşme','Tarih: {{tarih}}\nÖğrenci: {{ogrenci}}\nVeli: {{veli}}\nGörüşme nedeni: \nVeli görüşleri: \nÖğretmen gözlemleri: \nKararlar / takip tarihi: \nÖğretmen: {{ogretmen}}\nVeli imzası: __________________'),('PRESCHOOL_TRIP_REPORT','Gezi Tutanak Formu','Gezi','Gezi adı: \nTarih: {{tarih}}\nSınıf: {{sinif}}\nGidilen yer: \nKatılan öğrenci sayısı: \nGezi süreci ve gözlemler: \nAlınan önlemler: \nSonuç / değerlendirme: \nSorumlu öğretmen: {{ogretmen}}\nİdareci: {{idareci}}\nİmzalar: __________________'),('PRESCHOOL_TRIP_PERMISSION','Sınıf Gezi Veli İzin Listesi','Gezi','GEZİ / ETKİNLİK VELİ İZİN LİSTESİ\nGezi adı: \nGidilecek yer: \nTarih: {{tarih}}\nSınıf: {{sinif}}\n\nSıra | Öğrenci adı soyadı | Veli adı | Telefon | İzin durumu | Veli imzası\n\nSorumlu öğretmen: {{ogretmen}}\nİdare: {{idareci}}'),('PRESCHOOL_FILE_COVER','Öğrenci Dosyası Kapağı','Dosyalama','OKUL360 · ÖĞRENCİ GELİŞİM DOSYASI\nÖğrenci: {{ogrenci}}\nOkul numarası: {{okulno}}\nSınıf: {{sinif}}\nÖğretmen: {{ogretmen}}\nEğitim-öğretim yılı: \nFotoğraf alanı: [Öğrenci fotoğrafı]'),('PRESCHOOL_FILE_SPINE','Öğrenci Dosyası Sırtlığı','Dosyalama','{{ogrenci}}\n{{sinif}}\n{{okulno}}\nOkul360')]
        for row in extra: c.execute('INSERT OR IGNORE INTO document_templates(code,title,category,body) VALUES(?,?,?,?)',row)
        uploaded_templates=[
        ('UP_BECERI_EDINIM','Beceri Edinim Raporu','Gelişim','EK 4 · BECERİ EDİNİM RAPORU\n\nÇocuğun Adı Soyadı: {{ogrenci}}\tÇocuğun Doğum Tarihi: {{dogum}}\nÖğretmen Adı Soyadı: {{ogretmen}}\tOkula Başlama Tarihi: {{baslama}}\nRapor Tarihi: {{tarih}}\n\nALAN BECERİLERİ\nGözlem / değerlendirme:\n\nSOSYAL-DUYGUSAL ÖĞRENME BECERİLERİ\nGözlem / değerlendirme:\n\nKAVRAMSAL BECERİLER\nGözlem / değerlendirme:\n\nOKURYAZARLIK BECERİLERİ\nGözlem / değerlendirme:\n\nDEĞERLER\nGözlem / değerlendirme:\n\nEĞİLİMLER\nGözlem / değerlendirme:\n\nGENEL DEĞERLENDİRME VE ÖNERİLER\n'),
        ('UP_AILE_EGITIM','Aile Eğitimi İhtiyaç Belirleme Formu','Aile','EK 11 · AİLE EĞİTİMİ İHTİYAÇ BELİRLEME FORMU\nVeli adı soyadı: {{veli}}\tTarih: {{tarih}}\n\nEĞİTİM VERİLEBİLECEK KONULAR (uygun olanları işaretleyiniz)\n[ ] Okul öncesi eğitimin amacı ve önemi\n[ ] Çocuklarla iletişim\n[ ] Çocuk yetiştirme tutumları ve olumlu disiplin yöntemleri\n[ ] Okul öncesi dönemde çocuklarda görülen uyum ve davranış problemleri\n[ ] Okul öncesi eğitimde ailenin rolü – okul aile işbirliği\n[ ] Okul öncesi dönemde ahlak eğitimi\n[ ] Temel alışkanlıkların kazandırılması (tuvalet/uyku/beslenme vb.)\n[ ] Okul öncesi eğitimde çocuk kitapları\n[ ] Çocuk ve oyun\n[ ] İlkokula hazırlık ve bu süreçte aileye düşenler\n[ ] Bilinçli teknoloji kullanımı\n[ ] Diğer: ______________________________\n\nUYGUN GÖRÜLEN YÖNTEM\n[ ] Yüz yüze   [ ] Çevrim içi\n\nUYGUN GÖRÜLEN SIKLIK\n[ ] Her hafta   [ ] 2 haftada bir   [ ] Ayda bir\n\nUYGUN GÖRÜLEN ZAMAN\n[ ] Hafta içi sabah 10.30–11.30   [ ] Hafta içi akşam 17.30–18.30\n[ ] Hafta sonu sabah 10.30–11.30   [ ] Hafta sonu akşam 17.30–18.30\nEk görüş / öneri: ______________________________\n'),
        ('UP_BECERI_GOZLEM','Beceri Gözlem Formu','Gelişim','EK 2 · BECERİ GÖZLEM FORMU\nÇocuk: {{ogrenci}}\tYaş: {{yas}}\tTarih: {{tarih}}\nHer beceri için 1. ve 2. dönem düzeyini işaretleyiniz: İyi / Orta / Geliştirilmeli.\n\nALAN BECERİLERİ\nTÜRKÇE: Dinleme/izleme; Okuma; Konuşma; Erken okuryazarlık.\nMATEMATİK: Sayma; Matematiksel muhakeme; Problem çözme; Matematiksel temsil; Veriyle çalışma ve veriye dayalı karar verme.\nFEN: Bilimsel gözlem; Sınıflandırma; Tahmin; Operasyonel tanımlama; Deney; Bilimsel çıkarım; Model oluşturma; Kanıt kullanma; Sorgulama.\nSOSYAL: Zamanı algılama; Kanıta dayalı sorgulama; Değişim ve süreklilik; Sosyal katılım; Mekânsal düşünme; Coğrafi sorgulama/gözlem; Harita; Tablo-grafik-diyagram; Eleştirel ve sosyolojik düşünme; Finans.\nHAREKET VE SAĞLIK: Psikomotor; Sağlıklı yaşam; Sosyal/bilişsel hareket becerileri.\nSANAT: Sanat türlerini/tekniklerini anlama; Eser inceleme; Sanata değer verme; Uygulama.\nMÜZİK: Dinleme; Söyleme; Çalma; Müzikal hareket; Müzikal yaratıcılık.\n\nSOSYAL-DUYGUSAL ÖĞRENME BECERİLERİ\nBENLİK: Kendini tanıma; Kendini düzenleme; Kendine uyarlama.\nSOSYAL YAŞAM: İletişim; İş birliği; Sosyal farkındalık.\nORTAK/BİRLEŞİK: Uyum; Esneklik; Sorumlu karar verme.\n\nDEĞERLER\nAdalet; Aile bütünlüğü; Çalışkanlık; Dostluk; Duyarlılık; Dürüstlük; Estetik; Mahremiyet; Merhamet; Mütevazılık; Özgürlük; Sabır; Sağlıklı yaşam; Saygı; Sevgi; Sorumluluk; Tasarruf; Temizlik; Vatanseverlik; Yardımseverlik.\nHer başlık için 1. dönem: İyi / Orta / Geliştirilmeli; 2. dönem: İyi / Orta / Geliştirilmeli.\nAçıklamalar ve özel notlar:\n'),
        ('UP_AILE_KATILIM','Aile Katılımı Tercih Formu','Aile','EK 12 · AİLE KATILIMI TERCİH FORMU\nVeli adı soyadı: {{veli}}\tTarih: {{tarih}}\n\nUygun olduğunuz etkinlikleri işaretleyiniz:\n[ ] Gezilerde yardım edebilirim.\n[ ] Çay ve diğer özel toplantılara yardım edebilirim.\n[ ] Malzeme ve araç hazırlamak için düzenli gelebilirim.\n[ ] Öykü anlatabilirim.\n[ ] Oyun etkinliklerinde görev alabilirim.\n[ ] Deneylerde görev alabilirim.\n[ ] Müzik etkinliklerinde görev alabilirim, enstrüman çalabilirim.\n[ ] Tiyatro / drama etkinliklerinde görev alabilirim.\n[ ] Resim, deniz kabuğu gibi koleksiyonumu çocuklara gösterebilirim.\n[ ] Meslek tanıtımlarında görev alabilirim.\n[ ] Yemek pişirme, dikiş dikme gibi özel ilgilerimi paylaşabilirim.\n[ ] Eğitim ortamının hazırlanmasında yardım edebilirim.\n[ ] Evcil hayvanlarımı kuruma getirebilirim.\n[ ] Bilgisayar etkinliklerinde görev alabilirim.\n[ ] Diğer: ______________________________\nEk açıklama / uygun günler: ______________________________\n'),
        ('UP_AYLIK_PLAN','Aylık Plan Kontrol Çizelgesi','Planlama','EK 18 · AYLIK PLAN KONTROL ÇİZELGESİ\nÖğretmen: {{ogretmen}}\tEğitim yılı: {{egitim_yili}}\nAylar: Eylül | Ekim | Kasım | Aralık | Ocak | Şubat | Mart | Nisan | Mayıs | Haziran\nHer ay için ilgili beceri/eğilim/değer/okuryazarlık kazanımının planlandığını işaretleyiniz.\n\nKAVRAMSAL BECERİLER\nTemel: Saymak; Okumak; Yazmak-çizmek; Bulmak-seçmek; Belirlemek-işaret etmek; Ölçmek-sunmak; Çevirmek-kaydetmek.\nBütünleşik: Çelişki giderme; Gözlemleme; Özetleme; Çözümleme; Sınıflandırma; Bilgi toplama; Karşılaştırma; Sorgulama; Genelleme; Çıkarım; Gözleme dayalı tahmin; Yorumlama; Yansıtma; Muhakeme; Tümevarım; Tümdengelim; Değerlendirme; Sentezleme.\nİleri düzey: Problem çözme; Eleştirel düşünme.\n\nEĞİLİMLER\nBenlik: Merak; Bağımsızlık; Azim ve kararlılık; Kendine inanma; Kendine güvenme.\nSosyal: Empati; Sorumluluk; Girişkenlik; Güven; Oyuns everlik.\nEntelektüel: Odaklanma; Yaratıcılık; Açık fikirlilik; Analitik düşünme; Merak ettiği soruları sorma; Özgün düşünme.\n\nALAN BECERİLERİ\nTürkçe: Dinleme/izleme; Okuma; Konuşma; Erken okuryazarlık.\nMatematik: Sayma; Matematiksel muhakeme; Matematiksel problem çözme; Matematiksel temsil; Veriyle çalışma ve karar verme.\nFen: Bilimsel gözlem; Sınıflandırma; Tahmin; Operasyonel tanımlama; Deney; Çıkarım; Model; Kanıt; Sorgulama.\nSosyal: Zaman; Kanıtla sorgulama; Değişim/süreklilik; Sosyal katılım; Mekânsal düşünme; Coğrafi sorgulama/gözlem; Harita; Grafik/tablo; Eleştirel-sosyolojik düşünme; Finans.\nHareket ve sağlık; Sanat; Müzik becerileri.\n\nSOSYAL-DUYGUSAL: Benlik; Sosyal yaşam; Ortak/birleşik beceriler.\nDEĞERLER: Adalet; Aile bütünlüğü; Çalışkanlık; Dostluk; Duyarlılık; Dürüstlük; Estetik; Mahremiyet; Merhamet; Mütevazılık; Özgürlük; Sabır; Sağlıklı yaşam; Saygı; Sevgi; Sorumluluk; Tasarruf; Temizlik; Vatanseverlik; Yardımseverlik.\nOKURYAZARLIK: Bilgi; Dijital; Görsel; Kültür; Vatandaşlık; Veri; Sürdürülebilirlik okuryazarlığı.\nGENEL DEĞERLENDİRME:\n'),
        ]
        uploaded_templates.extend([
        ('UP_EMERGENCY_FORM','Acil Durumlarda Başvuru Formu (EK-3)','Öğrenci ve aile', '''{{okul}} · EK-3
ACİL DURUMLARDA BAŞVURU FORMU

ÇOCUĞUN
Adı Soyadı: {{ogrenci}}

ACİL DURUMLARDA BAŞVURULACAK ADRES VE TELEFONLAR

ÇOCUĞUN ANNESİ
Adı Soyadı: {{anne}}
Ev Adresi: {{adres}}
Ev Telefonu: 
İş Adresi: 
İş Telefonu: 
Cep Telefonu: {{anne_tel}}
Açıklamalar:

ÇOCUĞUN BABASI
Adı Soyadı: {{baba}}
Ev Adresi: {{adres}}
Ev Telefonu: 
İş Adresi: 
İş Telefonu: 
Cep Telefonu: {{baba_tel}}
Açıklamalar:

ANNE BABA DIŞINDA ARANILACAK ÜÇÜNCÜ ŞAHIS
Adı Soyadı: {{acil_kisi}}
Yakınlık derecesi: {{acil_yakinlik}}
Ev Adresi: 
Ev Telefonu: 
İş Adresi: 
İş Telefonu: 
Cep Telefonu: {{acil_tel}}
Açıklamalar:

OKULA GELİŞ VE DÖNÜŞ DURUMU
Aile: 
Servis: 
Diğer: 

Tarih: {{tarih}}
Velisinin imzası: ____________________
Adı Soyadı: {{veli}}'''),
        ('UP_APPLICATION_EK1A','Okul Öncesi Eğitim Kurumlarına Başvuru Formu (EK 1/a)','Öğrenci ve aile', '''(EK 1/a)
OKUL ÖNCESİ EĞİTİM KURUMLARINA BAŞVURU FORMU

ÇOCUĞUN
Adı-Soyadı: {{ogrenci}}
Doğum Yeri ve Tarihi: {{dogum_yeri}} / {{dogum}}
Cinsiyeti: {{cinsiyet}}
Okula Başlama Tarihi: {{baslama}}
Ev Adresi ve Telefonu: {{adres}} / {{telefon}}
Kan Grubu: {{kan_grubu}}
Sağlık Kontrollerini Yapan Hastane veya Doktorun Adı: {{saglik_kurumu}}
Nüfusa Kayıtlı Olduğu Yer: {{nufus_yeri}}
En Son İkametgâh Adresi: {{adres}}

ANNE
Adı-Soyadı: {{anne}}
Doğum Tarihi: {{anne_dogum}}
En Son Mezun Olduğu Okul: {{anne_egitim}}
Mesleği ve Açık İş Adresi: {{anne_meslek}}
Aylık Geliri: {{anne_gelir}}
Çalışma Saatleri: {{anne_calisma}}
Ev Adresi ve Telefonu: {{adres}} / {{anne_tel}}
Sağ-Ölü: {{anne_durum}}
Öz-Üvey: {{anne_oz_uevey}}

BABA
Adı-Soyadı: {{baba}}
Doğum Tarihi: {{baba_dogum}}
En Son Mezun Olduğu Okul: {{baba_egitim}}
Mesleği ve Açık İş Adresi: {{baba_meslek}}
Aylık Geliri: {{baba_gelir}}
Çalışma Saatleri: {{baba_calisma}}
Ev Adresi ve Telefonu: {{adres}} / {{baba_tel}}
Sağ-Ölü: {{baba_durum}}
Öz-Üvey: {{baba_oz_uevey}}

Tarih: {{tarih}}
Veli imzası: ____________________'''),
        ('UP_PRESCHOOL_PARENT_CONTRACT', 'Okul Öncesi Veli Sözleşme Örneği (yüklenen örnek)', 'Sözleşme', 'OKUL ÖNCESİ VELİ SÖZLEŞME ÖRNEĞİ\n\nİş bu sözleşme, {{okul}} müdürlüğü ile {{ogrenci}}’nın velisi olan {{veli}}’nın arasında okul öncesi eğitim alacak çocuğun eğitimine yönelik olarak karşılıklı yükümlülükleri belirlemek amacıyla düzenlenmiştir.\n\n1-Çorum İl Milli Eğitim Müdürlüğü İl Ücret Tespit Komisyonu tarafından {{egitim_yili}} eğitim-öğretim yılı için belirlenen sabahçı yemekli aylık ücret …………………. TL’dir.\n2-Veli belirlenen ücreti her ayın 15 ini takip eden ilk üç iş günü içinde okula ait banka hesap numarasına yatırıp, dekontunu okul yönetimine verir.\n3- Veli, okul yönetimince belirlenen eğitim şekline uymak zorundadır.\n4- Eylül ayı ile yarıyıl tatilinde aylık ücret tam olarak tahsil edilir.\n5- Haziran ayı ile 15 günden fazla rapora dayalı devamsızlık durumunda ise katkı payı alınmaz.\n6-Yönetmeliğin 7. Maddesinde belirtilen durumlara istinaden bir seferde 15 günden fazla süre ile eğitim-öğretime ara verilmesi durumlarında, alınan katkı payı bir sonraki ayın katkı payına sayılır.\n7- Çocuğu okula kayıt yaptırdığı halde hiçbir hizmet almadan kayıttan vazgeçilmesi halinde alınan katkı payı iade edilir.\n8-Çocukların devamsızlığından okul yönetimi haberdar edilir. Bulaşıcı bir hastalık nedeniyle okula gelmeyen çocuklar, hastalık sonrasında "okula devamında sakınca olmadığına dair sağlık kuruluşlarından alınan tabip raporu getirmek zorundadır. Çocukların kullandıkları ilaçların takibi veli tarafından yapılmak zorundadır. Bu konuda okul yönetiminden ve öğretmenden talepte bulunulamaz.\n9- Devamsızlık yapan çocukla ilgili olarak bu yönetmeliğin 18. Maddesinin 2. Fıkrasının (b) bendi gereği işlem yapılır. Hizmet aldığı halde katkı payı ödemeyen veliler için, alacağın tahsiline yönelik genel hükümler çerçevesinde işlem yapılır.\n10-Okul Öncesi Eğitim Programı gereğince yapılması gereken ve okulun bulunduğu belediye hudutları içerisinde gerçekleştirilecek müze ziyareti, tiyatro vb. sosyal etkinlikler ilgili mevzuatına göre yapılır.\n11-Okul yönetimince gerekli görülerek yakın çevre inceleme gezisi ve benzeri eğitim etkinliklerinin ücreti veli tarafından ayrıca karşılanır.\n12-Çocuklara maddi değeri yüksek olan kolye, küpe ve benzeri süs eşyaları takılmaz. Üzerinde isim yazılmayan çocuğa ait eşyanın ve izinsiz takılan süs eşyalarının kaybolması durumunda, öğretmen ya da okul yönetimi sorumlu değildir.\n13- Veli, okul yönetimi ve öğretmenin izni olmadan etkinlik sınıflarına giremez. Ancak, istekli olması durumunda önceden belirlenecek bir program doğrultusunda eğitim etkinliklerine katılabilir.\n14-Veli okul yönetimi ve grup öğretmenlerinin düzenlediği toplantılara katılmak zorundadır.\n15-Veli çocuğunu zamanında okula getirmek ve eğitim bitiminde okuldan almakla yükümlüdür.\n16-Okul yönetimi çocukları, sadece yönetmeliğin ekinde yer alan EK-1 Acil Durumlarda Başvuru Formunda belirtilen kişilere teslim eder. Zorunlu hallerde çocukların, EK-1 de belirtilen kişiler dışındaki şahıslar tarafından teslim alınması istenmesi durumunda, velinin okul yönetimine yazılı beyanda bulunması zorunludur.\n17- Veli, okul yönetiminin gerekli gördüğü durumlarda, çocuğunun sağlık taramasını, gerekirse tedavisini yaptırmak zorundadır.\n18. Bu sözleşmede belirtilmeyen hususlarda yönetmelik hükümleri uygulanır.\n19-Sözleşmede belirtilen hususlarla ilgili yaşanacak uyuşmazlık halinde Çorum ilindeki mahkemeler yetkilidir.\n\nİş bu sözleşme 20 madde olup …../…./20.. tarihinde iki nüsha olarak düzenlenmiş ve taraflarca imza edilmiştir.\n\nÖğrenci Velisi                                      Okul Müdürü\nAdı Soyadı: {{veli}}                                …………………………\nİmzası:                                             İmza:\n\n* Bu sözleşmeye yönetmelik maddelerine aykırı olmamak kaydıyla okul yönetimince gerektiğinde madde eklenebilir.\n\nKaynak belge: yüklenen 2024-2025 okul öncesi veli sözleşme örneği. Bu örnek, kaynak belgedeki hükümler korunarak okul adı ve eğitim yılı alanları otomatikleştirilmiştir. İmzaya açılmadan önce güncel mevzuat ve kurum uygulamasıyla idarece kontrol edilmelidir.'),
        ])
        for row in uploaded_templates: c.execute('INSERT OR IGNORE INTO document_templates(code,title,category,body) VALUES(?,?,?,?)',row)

def log(c, uid, action, entity, eid=None):
    now=stamp()
    c.execute("INSERT INTO audit(user_id,action,entity,entity_id,at) VALUES(?,?,?,?,?)",(uid,action,entity,eid,now))
    c.execute("INSERT INTO security_events(user_id,event,detail,at) VALUES(?,?,?,?)",(uid,action,f"{entity}:{eid if eid is not None else ''}",now))

def respond(h, code, obj, headers=None):
    raw=json.dumps(obj,ensure_ascii=False).encode()
    h.send_response(code); h.send_header("Content-Type","application/json; charset=utf-8")
    h.send_header("Content-Length",str(len(raw))); h.send_header("Cache-Control","no-store")
    if headers:
        for k,v in headers.items(): h.send_header(k,v)
    h.end_headers(); h.wfile.write(raw)

class Handler(BaseHTTPRequestHandler):
    server_version="Okul360LAN/1.0"
    def log_message(self,*a): pass
    def body(self):
        n=int(self.headers.get("Content-Length","0"))
        if n>3_500_000: raise ValueError("İstek boyutu sınırı aşıldı")
        return json.loads(self.rfile.read(n) or b"{}")
    def user(self):
        sid=self.headers.get("Cookie","").replace("okul360=","").split(";")[0].strip()
        with LOCK: u=SESSIONS.get(sid)
        if not u: return None
        with db() as c:
            row=c.execute("SELECT id,username,full_name,role,classroom_id,active,guardian_id FROM users WHERE id=?",(u,)).fetchone()
            return dict(row) if row and row["active"] else None
    def allowed(self, user, perm):
        return user and (user["role"]=="admin" or perm in ROLES.get(user["role"],[]))
    def do_GET(self):
        p=urlparse(self.path)
        if p.path=="/" or p.path=="/index.html":
            index_path=BASE/"static"/"index.html"
            if not index_path.exists(): index_path=BASE/"index.html"
            data=index_path.read_bytes()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data); return
        if p.path.startswith("/api/"): return self.api_get(p)
        self.send_error(404)
    def api_get(self,p):
        u=self.user()
        with db() as c:
            if u and p.path not in ("/api/status","/api/me"):
                c.execute("INSERT INTO security_events(user_id,event,detail,ip,at) VALUES(?,?,?,?,?)",(u["id"],"read",p.path,self.client_address[0],stamp()))
            if p.path=="/api/status":
                return respond(self,200,{"setup":c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]==0,"user":u})
            if p.path=="/api/me":
                if not u:return respond(self,401,{"error":"Oturum açılmalı"})
                return respond(self,200,{"user":u,"role_name":ROLE_NAMES.get(u["role"],u["role"])})
            if p.path=="/api/device-call-active":
                token=parse_qs(p.query).get("token",[""])[0]
                device=c.execute("SELECT * FROM classroom_devices WHERE device_token=? AND active=1",(token,)).fetchone()
                if not device:return respond(self,401,{"error":"Sınıf bilgisayarı eşleştirilmemiş"})
                c.execute("UPDATE classroom_devices SET last_seen=? WHERE id=?",(stamp(),device["id"]))
                row=c.execute("""SELECT sc.id,sc.created_at,s.first_name,s.last_name,s.photo_data,cl.name classroom
                    FROM student_calls sc JOIN students s ON s.id=sc.student_id LEFT JOIN classrooms cl ON cl.id=sc.classroom_id
                    WHERE sc.classroom_id=? AND sc.status='Çağrılıyor' ORDER BY sc.id DESC LIMIT 1""",(device["classroom_id"],)).fetchone()
                return respond(self,200,{"call":dict(row) if row else None,"classroom_id":device["classroom_id"]})
            if not u:return respond(self,401,{"error":"Oturum açılmalı"})
            if p.path=="/api/call-board":
                if u["role"] not in ("admin","principal","vice_principal","teacher","announcer"):return respond(self,403,{"error":"Bu ekran yalnızca okul personeline açıktır"})
                sql="""SELECT s.id,s.first_name,s.last_name,s.classroom_id,cl.name classroom,s.photo_data,COALESCE(g.session_name,'') session_name
                     FROM students s LEFT JOIN classrooms cl ON cl.id=s.classroom_id
                     LEFT JOIN student_call_groups g ON g.student_id=s.id WHERE s.status='Aktif' ORDER BY cl.name,s.first_name,s.last_name"""
                rows=[dict(x) for x in c.execute(sql).fetchall()]
                if u["role"]=="teacher": rows=[x for x in rows if x["classroom_id"]==u["classroom_id"]]
                return respond(self,200,rows)
            if p.path=="/api/call-active":
                if u["role"] not in ("admin","principal","vice_principal","teacher","announcer"):return respond(self,403,{"error":"Yetkiniz yok"})
                if not u.get("classroom_id"): return respond(self,200,{"call":None,"message":"Bu kullanıcıya sınıf atanmamış"})
                row=c.execute("""SELECT sc.id,sc.created_at,s.first_name,s.last_name,s.photo_data,cl.name classroom
                    FROM student_calls sc JOIN students s ON s.id=sc.student_id LEFT JOIN classrooms cl ON cl.id=sc.classroom_id
                    WHERE sc.classroom_id=? AND sc.status='Çağrılıyor' ORDER BY sc.id DESC LIMIT 1""",(u["classroom_id"],)).fetchone()
                return respond(self,200,{"call":dict(row) if row else None})
            if p.path=="/api/school-settings":
                if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                row=c.execute("SELECT school_name,education_year,logo_data FROM school_settings WHERE id=1").fetchone()
                return respond(self,200,dict(row) if row else {"school_name":"","education_year":"2026-2027","logo_data":""})
            if p.path=="/api/dashboard":
                if not self.allowed(u,"dashboard"):return respond(self,403,{"error":"Yetkiniz yok"})
                total=c.execute("SELECT COUNT(*) n FROM students WHERE status='Aktif'").fetchone()["n"]
                classes=c.execute("SELECT COUNT(*) n FROM classrooms WHERE active=1").fetchone()["n"]
                today=datetime.date.today().isoformat()
                present=c.execute("SELECT COUNT(*) n FROM attendance WHERE day=? AND status='Geldi'",(today,)).fetchone()["n"]
                absent=c.execute("SELECT COUNT(*) n FROM attendance WHERE day=? AND status='Gelmedi'",(today,)).fetchone()["n"]
                return respond(self,200,{"students":total,"classrooms":classes,"present":present,"absent":absent,"today":today})
            if p.path=="/api/students":
                if not (self.allowed(u,"students") or self.allowed(u,"students_read")):return respond(self,403,{"error":"Yetkiniz yok"})
                q=c.execute("""SELECT s.*,cl.name classroom,
                  (SELECT g.phone FROM guardians g JOIN student_guardians sg ON sg.guardian_id=g.id WHERE sg.student_id=s.id AND lower(g.relation) LIKE '%anne%' ORDER BY g.id LIMIT 1) mother_phone,
                  (SELECT g.phone FROM guardians g JOIN student_guardians sg ON sg.guardian_id=g.id WHERE sg.student_id=s.id AND lower(g.relation) LIKE '%baba%' ORDER BY g.id LIMIT 1) father_phone
                  FROM students s LEFT JOIN classrooms cl ON cl.id=s.classroom_id
                  ORDER BY s.last_name,s.first_name""").fetchall()
                rows=[dict(x) for x in q]
                if u["role"]=="teacher":
                    # Öğretmen yalnızca kendi sınıfındaki öğrencileri görür; sınıf listesi için kimlik alanı yetkili sınıf öğretmenine sunulur.
                    rows=[x for x in rows if x["classroom_id"]==u["classroom_id"]]
                if u["role"]=="parent":
                    rows=[x for x in rows if c.execute("SELECT 1 FROM student_guardians WHERE student_id=? AND guardian_id=?",(x["id"],u.get("guardian_id"))).fetchone()]
                    for x in rows:
                        x["tc_no"]=""
                        x["extra_json"]="{}"
                return respond(self,200,rows)
            if p.path=="/api/classrooms":
                if not (self.allowed(u,"classrooms") or self.allowed(u,"classrooms_read")):return respond(self,403,{"error":"Yetkiniz yok"})
                rows=[dict(x) for x in c.execute("SELECT cl.*,u.full_name teacher FROM classrooms cl LEFT JOIN users u ON u.id=cl.teacher_id WHERE cl.active=1 ORDER BY cl.name")]
                if u["role"]=="teacher": rows=[x for x in rows if x["id"]==u["classroom_id"]]
                return respond(self,200,rows)
            if p.path=="/api/classroom-devices":
                if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Sınıf bilgisayarı eşleştirmelerini yalnızca idare görüntüleyebilir"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT d.id,d.classroom_id,d.device_name,d.active,d.created_at,d.last_seen,cl.name classroom FROM classroom_devices d JOIN classrooms cl ON cl.id=d.classroom_id ORDER BY cl.name,d.id")])
            if p.path=="/api/guardians":
                if not (self.allowed(u,"guardians") or self.allowed(u,"guardians_read")):return respond(self,403,{"error":"Yetkiniz yok"})
                rows=[dict(x) for x in c.execute("""SELECT g.*,group_concat(s.first_name||' '||s.last_name, ', ') students
                  FROM guardians g LEFT JOIN student_guardians sg ON sg.guardian_id=g.id LEFT JOIN students s ON s.id=sg.student_id
                  GROUP BY g.id ORDER BY g.full_name""")]
                if u["role"]=="teacher":
                    allowed_ids={x["id"] for x in c.execute("SELECT id FROM students WHERE classroom_id=?",(u["classroom_id"],))}
                    rows=[x for x in rows if any((ln.strip() in (x.get("students") or "")) for ln in [])] if False else rows
                    rows=[x for x in rows if c.execute("SELECT 1 FROM student_guardians sg JOIN students s ON s.id=sg.student_id WHERE sg.guardian_id=? AND s.classroom_id=? LIMIT 1",(x["id"],u["classroom_id"])).fetchone()]
                return respond(self,200,rows)
            if p.path in ("/api/attendance","/api/observations","/api/forms","/api/documents"):
                key=p.path.split("/")[-1]
                perm={"attendance":"attendance","observations":"observations","forms":"forms","documents":"documents"}[key]
                if not (self.allowed(u,perm) or self.allowed(u,perm+"_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                qs=parse_qs(p.query); sid=qs.get("student_id",[None])[0]
                sql={"attendance":"SELECT a.*,s.first_name||' '||s.last_name student FROM attendance a JOIN students s ON s.id=a.student_id ORDER BY day DESC,id DESC",
                     "observations":"SELECT o.*,s.first_name||' '||s.last_name student FROM observations o JOIN students s ON s.id=o.student_id ORDER BY day DESC,id DESC",
                     "forms":"SELECT f.*,s.first_name||' '||s.last_name student FROM forms f LEFT JOIN students s ON s.id=f.student_id ORDER BY day DESC,id DESC",
                     "documents":"SELECT d.*,s.first_name||' '||s.last_name student FROM documents d LEFT JOIN students s ON s.id=d.student_id ORDER BY day DESC,id DESC"}[key]
                rows=[dict(x) for x in c.execute(sql)]
                if sid: rows=[x for x in rows if str(x.get("student_id"))==str(sid)]
                if u["role"]=="teacher":
                    allowed_ids={x["id"] for x in c.execute("SELECT id FROM students WHERE classroom_id=?",(u["classroom_id"],))}
                    rows=[x for x in rows if x.get("student_id") in allowed_ids]
                return respond(self,200,rows)
            if p.path=="/api/meeting-participants":
                if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                rows=[dict(x) for x in c.execute("SELECT u.id,u.full_name,u.role,COALESCE(NULLIF(sp.title,''),u.role) title FROM users u LEFT JOIN staff_profiles sp ON sp.user_id=u.id WHERE u.role IN ('principal','vice_principal','teacher') AND u.active=1 ORDER BY CASE u.role WHEN 'principal' THEN 0 WHEN 'vice_principal' THEN 1 ELSE 2 END,u.full_name")]
                return respond(self,200,rows)
            if p.path=="/api/staff":
                if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                rows=[dict(x) for x in c.execute("SELECT u.id,u.full_name,u.role,u.classroom_id,cl.name classroom,sp.phone,sp.email,sp.address,sp.title,sp.branch,sp.emergency_contact,sp.education,sp.start_date,sp.personnel_no,sp.photo_data FROM users u LEFT JOIN classrooms cl ON cl.id=u.classroom_id LEFT JOIN staff_profiles sp ON sp.user_id=u.id WHERE u.role IN ('principal','vice_principal','teacher') AND u.active=1 ORDER BY u.role,u.full_name")]
                if u["role"]=="teacher": rows=[x for x in rows if x["id"]==u["id"]]
                return respond(self,200,rows)
            if p.path=="/api/meetings":
                if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT m.*,u.full_name creator FROM meetings m LEFT JOIN users u ON u.id=m.created_by ORDER BY m.day DESC,m.id DESC")])
            if p.path=="/api/trips":
                if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT t.*,cl.name classroom FROM trips t LEFT JOIN classrooms cl ON cl.id=t.classroom_id ORDER BY t.day DESC,t.id DESC")])
            if p.path=="/api/users":
                if not self.allowed(u,"users"):return respond(self,403,{"error":"Yalnızca sistem yöneticisi kullanıcı yönetebilir"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT id,username,full_name,role,classroom_id,active FROM users ORDER BY full_name")])
            if p.path=="/api/reports/saved":
                if not (self.allowed(u,"reports") or self.allowed(u,"reports_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                sid=parse_qs(p.query).get("student_id",[None])[0]
                if not sid:return respond(self,400,{"error":"Öğrenci seçilmeli"})
                st=c.execute("SELECT classroom_id FROM students WHERE id=?",(sid,)).fetchone()
                if not st:return respond(self,404,{"error":"Öğrenci bulunamadı"})
                if u["role"]=="teacher" and st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT * FROM development_reports WHERE student_id=? ORDER BY created_at DESC",(sid,))])
            if p.path=="/api/reports":
                if not (self.allowed(u,"reports") or self.allowed(u,"reports_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                sid=parse_qs(p.query).get("student_id",[None])[0]
                if not sid:return respond(self,400,{"error":"Öğrenci seçilmeli"})
                st=c.execute("SELECT s.*,cl.name classroom FROM students s LEFT JOIN classrooms cl ON cl.id=s.classroom_id WHERE s.id=?",(sid,)).fetchone()
                if not st:return respond(self,404,{"error":"Öğrenci bulunamadı"})
                if u["role"]=="teacher" and st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                qs=parse_qs(p.query); start=qs.get("start",["0001-01-01"])[0]; end=qs.get("end",["9999-12-31"])[0]
                obs=[dict(x) for x in c.execute("SELECT * FROM observations WHERE student_id=? AND day BETWEEN ? AND ? ORDER BY day",(sid,start,end))]
                att=[dict(x) for x in c.execute("SELECT day,status,note FROM attendance WHERE student_id=? AND day BETWEEN ? AND ? ORDER BY day",(sid,start,end))]
                return respond(self,200,{"student":dict(st),"observations":obs,"attendance":att,"period_start":start,"period_end":end})
            if p.path=="/api/templates":
                if not (self.allowed(u,"documents") or self.allowed(u,"documents_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT * FROM document_templates WHERE active=1 ORDER BY category,title")])
            if p.path=="/api/approvals":
                if not (self.allowed(u,"documents") or self.allowed(u,"documents_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                return respond(self,200,[dict(x) for x in c.execute("SELECT a.*,u.full_name requester FROM approvals a LEFT JOIN users u ON u.id=a.requested_by ORDER BY a.id DESC")])
            if p.path=="/api/export/student":
                if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Dışa aktarma yetkisi idare ile sınırlıdır"})
                sid=parse_qs(p.query).get("student_id",[None])[0]
                if not sid:return respond(self,400,{"error":"Öğrenci seçilmeli"})
                out={}
                for table_name in ("students","attendance","observations","forms","documents"):
                    if table_name=="students": row=c.execute("SELECT * FROM students WHERE id=?",(sid,)).fetchone(); out[table_name]=dict(row) if row else None
                    else: out[table_name]=[dict(x) for x in c.execute(f"SELECT * FROM {table_name} WHERE student_id=?",(sid,))]
                out["guardians"]=[dict(x) for x in c.execute("SELECT g.* FROM guardians g JOIN student_guardians sg ON sg.guardian_id=g.id WHERE sg.student_id=?",(sid,))]
                return respond(self,200,out)
            if p.path=="/api/kvkk":
                if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"KVKK kayıtlarına yalnızca yetkili idare erişebilir"})
                return respond(self,200,{"consents":[dict(x) for x in c.execute("SELECT gc.*,g.full_name guardian FROM guardian_consents gc JOIN guardians g ON g.id=gc.guardian_id ORDER BY recorded_at DESC")],"requests":[dict(x) for x in c.execute("SELECT * FROM kvkk_requests ORDER BY created_at DESC")],"events":[dict(x) for x in c.execute("SELECT se.*,u.full_name FROM security_events se LEFT JOIN users u ON u.id=se.user_id ORDER BY se.id DESC LIMIT 200")]})
            if p.path=="/api/backup-settings":
                if u["role"] not in ("admin","principal"):return respond(self,403,{"error":"Yalnızca sistem yöneticisi veya müdür"})
                return respond(self,200,dict(c.execute("SELECT * FROM backup_settings WHERE id=1").fetchone()))
            if p.path=="/api/parent/summary":
                if u["role"]!="parent":return respond(self,403,{"error":"Veli portalı hesabı gerekli"})
                gid=u.get("guardian_id")
                kids=[dict(x) for x in c.execute("SELECT s.id,s.first_name,s.last_name,s.birth_date,cl.name classroom FROM students s JOIN student_guardians sg ON sg.student_id=s.id LEFT JOIN classrooms cl ON cl.id=s.classroom_id WHERE sg.guardian_id=? AND s.status='Aktif'",(gid,))]
                out=[]
                for kid in kids:
                    kid["attendance"]=[dict(x) for x in c.execute("SELECT day,status FROM attendance WHERE student_id=? ORDER BY day DESC LIMIT 20",(kid["id"],))]
                    kid["documents"]=[dict(x) for x in c.execute("SELECT id,doc_type,day,title,body FROM documents WHERE student_id=? ORDER BY day DESC LIMIT 20",(kid["id"],))]
                    out.append(kid)
                return respond(self,200,{"children":out})
        return respond(self,404,{"error":"Bulunamadı"})
    def do_POST(self):
        p=urlparse(self.path)
        try: d=self.body()
        except Exception as e:return respond(self,400,{"error":str(e)})
        with db() as c:
            count=c.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
            if p.path=="/api/setup":
                if count:return respond(self,403,{"error":"İlk kurulum zaten tamamlanmış"})
                if len(d.get("password",""))<10:return respond(self,400,{"error":"Parola en az 10 karakter olmalı"})
                name=(d.get("full_name") or "").strip(); username=(d.get("username") or "").strip()
                if not name or not username:return respond(self,400,{"error":"Ad ve kullanıcı adı gerekli"})
                c.execute("INSERT INTO users(username,full_name,password,role,created_at) VALUES(?,?,?,?,?)",(username,name,pw_hash(d["password"]),"admin",stamp()))
                return respond(self,200,{"ok":True})
            if p.path=="/api/login":
                row=c.execute("SELECT * FROM users WHERE username=? AND active=1",(d.get("username",""),)).fetchone()
                if not row or not pw_ok(d.get("password",""),row["password"]):return respond(self,401,{"error":"Kullanıcı adı veya parola hatalı"})
                sid=secrets.token_urlsafe(32)
                with LOCK: SESSIONS[sid]=row["id"]
                return respond(self,200,{"ok":True,"user":{"id":row["id"],"full_name":row["full_name"],"role":row["role"],"guardian_id":row["guardian_id"]}},{"Set-Cookie":f"okul360={sid}; HttpOnly; SameSite=Lax; Path=/"})
            if p.path=="/api/device-pair":
                code=(d.get("pairing_code") or "").strip().upper()
                device=c.execute("SELECT * FROM classroom_devices WHERE pairing_code=? AND active=1",(code,)).fetchone()
                if not device:return respond(self,400,{"error":"Eşleştirme kodu geçersiz veya devre dışı"})
                token=secrets.token_urlsafe(32)
                c.execute("UPDATE classroom_devices SET device_token=?,device_name=?,last_seen=?,pairing_code=? WHERE id=?",(token,(d.get("device_name") or "Sınıf bilgisayarı")[:100],stamp(),secrets.token_hex(4).upper(),device["id"]))
                return respond(self,200,{"ok":True,"token":token,"classroom":c.execute("SELECT name FROM classrooms WHERE id=?",(device["classroom_id"],)).fetchone()["name"]})
            if p.path=="/api/device-call-ack":
                token=(d.get("token") or "").strip(); cid=int(d.get("call_id") or 0)
                device=c.execute("SELECT classroom_id FROM classroom_devices WHERE device_token=? AND active=1",(token,)).fetchone()
                if not device:return respond(self,401,{"error":"Sınıf bilgisayarı eşleştirilmemiş"})
                row=c.execute("SELECT classroom_id FROM student_calls WHERE id=? AND status='Çağrılıyor'",(cid,)).fetchone()
                if not row or row["classroom_id"]!=device["classroom_id"]:return respond(self,404,{"error":"Bu sınıfta aktif çağrı bulunamadı"})
                c.execute("UPDATE student_calls SET status='Teslim edildi',acknowledged_at=? WHERE id=?",(stamp(),cid))
                return respond(self,200,{"ok":True})
            u=self.user()
            if not u:return respond(self,401,{"error":"Oturum açılmalı"})
            try:
                if p.path=="/api/classroom-devices":
                    if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Yetkiniz yok"})
                    classroom_id=int(d.get("classroom_id") or 0)
                    if not c.execute("SELECT 1 FROM classrooms WHERE id=? AND active=1",(classroom_id,)).fetchone():raise ValueError("Sınıf bulunamadı")
                    code=secrets.token_hex(4).upper()
                    cur=c.execute("INSERT INTO classroom_devices(classroom_id,device_name,pairing_code,created_at) VALUES(?,?,?,?)",(classroom_id,(d.get("device_name") or "Sınıf bilgisayarı")[:100],code,stamp()))
                    log(c,u["id"],"create","classroom_device",cur.lastrowid)
                    return respond(self,200,{"id":cur.lastrowid,"pairing_code":code})
                if p.path.startswith("/api/classroom-devices/") and p.path.endswith("/disable"):
                    if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Yetkiniz yok"})
                    did=int(p.path.split("/")[3]);c.execute("UPDATE classroom_devices SET active=0,device_token=NULL WHERE id=?",(did,));log(c,u["id"],"disable","classroom_device",did)
                    return respond(self,200,{"ok":True})
                if p.path=="/api/call-group":
                    if u["role"] not in ("admin","principal","vice_principal","announcer"):return respond(self,403,{"error":"Öğrenci gruplarını yalnızca idare düzenleyebilir"})
                    sid=int(d.get("student_id") or 0); group=d.get("session_name") or ""
                    if group not in ("Sabahçı","Öğlenci"):raise ValueError("Sabahçı veya Öğlenci seçin")
                    if not c.execute("SELECT 1 FROM students WHERE id=? AND status='Aktif'",(sid,)).fetchone():raise ValueError("Aktif öğrenci bulunamadı")
                    c.execute("INSERT INTO student_call_groups(student_id,session_name,updated_by,updated_at) VALUES(?,?,?,?) ON CONFLICT(student_id) DO UPDATE SET session_name=excluded.session_name,updated_by=excluded.updated_by,updated_at=excluded.updated_at",(sid,group,u["id"],stamp()))
                    return respond(self,200,{"ok":True})
                if p.path=="/api/call":
                    if u["role"] not in ("admin","principal","vice_principal","announcer"):return respond(self,403,{"error":"Anons başlatma yetkisi idare hesaplarıyla sınırlıdır"})
                    sid=int(d.get("student_id") or 0)
                    st=c.execute("SELECT id,classroom_id,status FROM students WHERE id=?",(sid,)).fetchone()
                    if not st or st["status"]!='Aktif':raise ValueError("Aktif öğrenci bulunamadı")
                    if not st["classroom_id"]:raise ValueError("Öğrencinin sınıfı tanımlı değil")
                    c.execute("UPDATE student_calls SET status='Yeni çağrı ile kapandı' WHERE classroom_id=? AND status='Çağrılıyor'",(st["classroom_id"],))
                    cur=c.execute("INSERT INTO student_calls(student_id,classroom_id,created_by,created_at,status) VALUES(?,?,?,?, 'Çağrılıyor')",(sid,st["classroom_id"],u["id"],stamp()))
                    return respond(self,200,{"ok":True,"id":cur.lastrowid})
                if p.path=="/api/call-ack":
                    if u["role"] not in ("admin","principal","vice_principal","teacher","announcer"):return respond(self,403,{"error":"Yetkiniz yok"})
                    cid=int(d.get("call_id") or 0)
                    row=c.execute("SELECT classroom_id FROM student_calls WHERE id=? AND status='Çağrılıyor'",(cid,)).fetchone()
                    if not row:return respond(self,404,{"error":"Aktif çağrı bulunamadı"})
                    if u["role"]=="teacher" and row["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu çağrı sizin sınıfınıza ait değil"})
                    c.execute("UPDATE student_calls SET status='Teslim edildi',acknowledged_by=?,acknowledged_at=? WHERE id=?",(u["id"],stamp(),cid))
                    return respond(self,200,{"ok":True})
                if p.path=="/api/school-settings":
                    if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Okul bilgilerini düzenleme yetkiniz yok"})
                    name=(d.get("school_name") or "").strip(); year=(d.get("education_year") or "").strip(); logo=d.get("logo_data") or ""
                    if len(logo)>2500000:raise ValueError("Logo dosyası çok büyük. 1,5 MB altında bir görsel seçin.")
                    c.execute("INSERT INTO school_settings(id,school_name,education_year,logo_data) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET school_name=excluded.school_name,education_year=excluded.education_year,logo_data=excluded.logo_data",(name,year,logo))
                    log(c,u["id"],"update","school_settings",1);return respond(self,200,{"ok":True})
                if p.path=="/api/change-password":
                    if len(d.get("new_password",""))<10:raise ValueError("Yeni parola en az 10 karakter olmalı")
                    row=c.execute("SELECT password,guardian_id FROM users WHERE id=?",(u["id"],)).fetchone()
                    if not row or not pw_ok(d.get("old_password",""),row["password"]):return respond(self,400,{"error":"Mevcut parola hatalı"})
                    hashed=pw_hash(d["new_password"])
                    c.execute("UPDATE users SET password=? WHERE id=?",(hashed,u["id"]))
                    if row["guardian_id"]:c.execute("UPDATE guardians SET portal_password=? WHERE id=?",(hashed,row["guardian_id"]))
                    log(c,u["id"],"change_password","user",u["id"]);return respond(self,200,{"ok":True})
                if p.path=="/api/logout":
                    sid=self.headers.get("Cookie","").replace("okul360=","").split(";")[0].strip()
                    with LOCK: SESSIONS.pop(sid,None)
                    return respond(self,200,{"ok":True},{"Set-Cookie":"okul360=; Max-Age=0; Path=/; HttpOnly"})
                if p.path=="/api/classrooms":
                    if not self.allowed(u,"classrooms"):return respond(self,403,{"error":"Yetkiniz yok"})
                    name=(d.get("name") or "").strip()
                    if not name:raise ValueError("Sınıf adı gerekli")
                    cur=c.execute("INSERT INTO classrooms(name,age_group,teacher_id,created_at) VALUES(?,?,?,?)",(name,d.get("age_group",""),d.get("teacher_id") or None,stamp()))
                    log(c,u["id"],"create","classroom",cur.lastrowid); return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/students":
                    if not self.allowed(u,"students"):return respond(self,403,{"error":"Öğrenci kaydı için idare yetkisi gerekli"})
                    if not d.get("first_name") or not d.get("last_name"):raise ValueError("Ad ve soyad zorunlu")
                    cur=c.execute("""INSERT INTO students(school_no,first_name,last_name,birth_date,gender,classroom_id,start_date,notes,created_at,updated_at,tc_no,education_year,photo_data,extra_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(d.get("school_no") or None,d["first_name"].strip(),d["last_name"].strip(),d.get("birth_date",""),d.get("gender",""),d.get("classroom_id") or None,d.get("start_date") or datetime.date.today().isoformat(),d.get("notes",""),stamp(),stamp(),d.get("tc_no",""),d.get("education_year",""),d.get("photo_data",""),json.dumps(d.get("extra",{}),ensure_ascii=False)))
                    sid=cur.lastrowid
                    guardian_rows=list(d.get("guardians") or [])
                    if d.get("guardian"): guardian_rows.append(d["guardian"])
                    for g in guardian_rows:
                        if not g.get("full_name"): continue
                        gc=c.execute("INSERT INTO guardians(full_name,relation,phone,email,address,created_at) VALUES(?,?,?,?,?,?)",(g.get("full_name"),g.get("relation",""),g.get("phone",""),g.get("email",""),g.get("address",""),stamp()))
                        c.execute("INSERT INTO student_guardians VALUES(?,?)",(sid,gc.lastrowid))
                    log(c,u["id"],"create","student",sid); return respond(self,200,{"id":sid})
                if p.path=="/api/guardians":
                    if not self.allowed(u,"guardians"):return respond(self,403,{"error":"Veli kaydı için idare yetkisi gerekli"})
                    cur=c.execute("INSERT INTO guardians(full_name,relation,phone,email,address,created_at) VALUES(?,?,?,?,?,?)",(d.get("full_name"),d.get("relation",""),d.get("phone",""),d.get("email",""),d.get("address",""),stamp()))
                    if d.get("student_id"):c.execute("INSERT OR IGNORE INTO student_guardians VALUES(?,?)",(d["student_id"],cur.lastrowid))
                    log(c,u["id"],"create","guardian",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/attendance":
                    if not (self.allowed(u,"attendance") or self.allowed(u,"attendance_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                    student=c.execute("SELECT * FROM students WHERE id=?",(d.get("student_id"),)).fetchone()
                    if not student:raise ValueError("Öğrenci bulunamadı")
                    if u["role"]=="teacher" and student["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                    c.execute("""INSERT INTO attendance(student_id,day,status,note,entered_by,created_at) VALUES(?,?,?,?,?,?)
                    ON CONFLICT(student_id,day) DO UPDATE SET status=excluded.status,note=excluded.note,entered_by=excluded.entered_by""",(d["student_id"],d.get("day") or datetime.date.today().isoformat(),d["status"],d.get("note",""),u["id"],stamp()))
                    log(c,u["id"],"upsert","attendance",d["student_id"]);return respond(self,200,{"ok":True})
                if p.path=="/api/observations":
                    if not (self.allowed(u,"observations") or self.allowed(u,"observations_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                    student=c.execute("SELECT * FROM students WHERE id=?",(d.get("student_id"),)).fetchone()
                    if not student:raise ValueError("Öğrenci bulunamadı")
                    if u["role"]=="teacher" and student["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                    cur=c.execute("INSERT INTO observations(student_id,day,area,title,detail,next_step,entered_by,created_at) VALUES(?,?,?,?,?,?,?,?)",(d["student_id"],d.get("day") or datetime.date.today().isoformat(),d.get("area","Genel"),d.get("title","Gözlem"),d.get("detail",""),d.get("next_step",""),u["id"],stamp()))
                    log(c,u["id"],"create","observation",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/forms":
                    if not (self.allowed(u,"forms") or self.allowed(u,"forms_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                    sid=d.get("student_id") or None
                    if u["role"]=="teacher" and sid:
                        st=c.execute("SELECT classroom_id FROM students WHERE id=?",(sid,)).fetchone()
                        if not st or st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                    cur=c.execute("INSERT INTO forms(student_id,form_type,day,title,payload,created_by,created_at) VALUES(?,?,?,?,?,?,?)",(sid,d.get("form_type","Genel Form"),d.get("day") or datetime.date.today().isoformat(),d.get("title","Form"),json.dumps(d.get("payload",{}),ensure_ascii=False),u["id"],stamp()))
                    log(c,u["id"],"create","form",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/documents":
                    if not (self.allowed(u,"documents") or self.allowed(u,"documents_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                    sid=d.get("student_id") or None
                    if u["role"]=="teacher" and sid:
                        st=c.execute("SELECT classroom_id FROM students WHERE id=?",(sid,)).fetchone()
                        if not st or st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                    cur=c.execute("INSERT INTO documents(student_id,doc_type,day,title,body,created_by,created_at) VALUES(?,?,?,?,?,?,?)",(sid,d.get("doc_type","Belge"),d.get("day") or datetime.date.today().isoformat(),d.get("title","Belge"),d.get("body",""),u["id"],stamp()))
                    log(c,u["id"],"create","document",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path.startswith("/api/staff/"):
                    if u["role"] not in ("admin","principal"):return respond(self,403,{"error":"Özlük bilgilerini yalnızca idare düzenleyebilir"})
                    uid=int(p.path.rsplit("/",1)[-1]); target=c.execute("SELECT id,role FROM users WHERE id=? AND role IN ('principal','vice_principal','teacher')",(uid,)).fetchone()
                    if not target:raise ValueError("Personel bulunamadı")
                    c.execute("INSERT INTO staff_profiles(user_id,phone,email,address,title,branch,emergency_contact,education,start_date,personnel_no,photo_data) VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET phone=excluded.phone,email=excluded.email,address=excluded.address,title=excluded.title,branch=excluded.branch,emergency_contact=excluded.emergency_contact,education=excluded.education,start_date=excluded.start_date,personnel_no=excluded.personnel_no,photo_data=CASE WHEN excluded.photo_data='' THEN staff_profiles.photo_data ELSE excluded.photo_data END",(uid,d.get("phone",""),d.get("email",""),d.get("address",""),d.get("title",""),d.get("branch",""),d.get("emergency_contact",""),d.get("education",""),d.get("start_date",""),d.get("personnel_no",""),d.get("photo_data","")))
                    if target["role"]=="teacher" and "classroom_id" in d:
                        c.execute("UPDATE classrooms SET teacher_id=NULL WHERE teacher_id=?",(uid,))
                        c.execute("UPDATE users SET classroom_id=? WHERE id=?",(d.get("classroom_id") or None,uid))
                        if d.get("classroom_id"): c.execute("UPDATE classrooms SET teacher_id=? WHERE id=?",(uid,d.get("classroom_id")))
                    log(c,u["id"],"update","staff_profile",uid);return respond(self,200,{"ok":True})
                if p.path=="/api/meetings":
                    if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                    cur=c.execute("INSERT INTO meetings(title,meeting_type,day,start_time,location,agenda,minutes,decisions,attendees,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(d.get("title","Toplantı"),d.get("meeting_type","Öğretmenler Kurulu"),d.get("day") or datetime.date.today().isoformat(),d.get("start_time",""),d.get("location",""),d.get("agenda",""),d.get("minutes",""),d.get("decisions",""),d.get("attendees",""),u["id"],stamp(),stamp()))
                    log(c,u["id"],"create","meeting",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/trips":
                    if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
                    cur=c.execute("INSERT INTO trips(title,day,destination,classroom_id,purpose,transport,responsible,notes,created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(d.get("title","Gezi"),d.get("day") or datetime.date.today().isoformat(),d.get("destination",""),d.get("classroom_id") or None,d.get("purpose",""),d.get("transport",""),d.get("responsible",u["full_name"]),d.get("notes",""),u["id"],stamp()))
                    log(c,u["id"],"create","trip",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/reports":
                    if not (self.allowed(u,"reports") or self.allowed(u,"reports_own")):return respond(self,403,{"error":"Yetkiniz yok"})
                    sid=int(d.get("student_id")); st=c.execute("SELECT classroom_id FROM students WHERE id=?",(sid,)).fetchone()
                    if not st:raise ValueError("Öğrenci bulunamadı")
                    if u["role"]=="teacher" and st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu öğrenci sizin sınıfınızda değil"})
                    cur=c.execute("INSERT INTO development_reports(student_id,period_start,period_end,summary,strengths,support_plan,created_by,created_at) VALUES(?,?,?,?,?,?,?,?)",(sid,d["period_start"],d["period_end"],d.get("summary",""),d.get("strengths",""),d.get("support_plan",""),u["id"],stamp()))
                    log(c,u["id"],"create","development_report",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/approvals":
                    if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Onay talebi yalnızca idare tarafından yönetilir"})
                    cur=c.execute("INSERT INTO approvals(entity_type,entity_id,requested_by,decision,note,created_at) VALUES(?,?,?,?,?,?)",(d.get("entity_type","document"),d.get("entity_id"),u["id"],"Bekliyor",d.get("note",""),stamp()))
                    log(c,u["id"],"request_approval",d.get("entity_type","document"),d.get("entity_id"));return respond(self,200,{"id":cur.lastrowid})
                if p.path.startswith("/api/approvals/") and p.path.endswith("/decision"):
                    if u["role"] not in ("admin","principal"):return respond(self,403,{"error":"Onay yetkisi müdür veya sistem yöneticisinde"})
                    aid=int(p.path.split("/")[3]); decision=d.get("decision")
                    if decision not in ("Onaylandı","Reddedildi"):raise ValueError("Geçersiz karar")
                    c.execute("UPDATE approvals SET approver_id=?,approver_name=?,decision=?,note=?,decided_at=? WHERE id=?",(u["id"],u["full_name"],decision,d.get("note",""),stamp(),aid))
                    log(c,u["id"],"approval_"+decision,"approval",aid);return respond(self,200,{"ok":True})
                if p.path=="/api/kvkk/consents":
                    if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Yetkiniz yok"})
                    if d.get("status") not in ("Verildi","Reddedildi","Geri çekildi"):raise ValueError("Geçersiz rıza durumu")
                    cur=c.execute("INSERT INTO guardian_consents(guardian_id,purpose,status,detail,recorded_by,recorded_at) VALUES(?,?,?,?,?,?)",(d["guardian_id"],d["purpose"],d["status"],d.get("detail",""),u["id"],stamp()))
                    log(c,u["id"],"record_consent","guardian",d["guardian_id"]);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/kvkk/requests":
                    if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Yetkiniz yok"})
                    cur=c.execute("INSERT INTO kvkk_requests(guardian_id,student_id,request_type,detail,created_at) VALUES(?,?,?,?,?)",(d.get("guardian_id"),d.get("student_id"),d["request_type"],d.get("detail",""),stamp()))
                    log(c,u["id"],"create_kvkk_request","request",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/parent/requests":
                    if u["role"]!="parent":return respond(self,403,{"error":"Veli portalı hesabı gerekli"})
                    cur=c.execute("INSERT INTO kvkk_requests(guardian_id,student_id,request_type,detail,created_at) VALUES(?,?,?,?,?)",(u.get("guardian_id"),d.get("student_id"),d["request_type"],d.get("detail",""),stamp()))
                    log(c,u["id"],"parent_request","request",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
                if p.path=="/api/parent/consent":
                    if u["role"]!="parent":return respond(self,403,{"error":"Veli portalı hesabı gerekli"})
                    c.execute("INSERT INTO guardian_consents(guardian_id,purpose,status,detail,recorded_by,recorded_at) VALUES(?,?,?,?,?,?)",(u["guardian_id"],d["purpose"],d["status"],d.get("detail",""),u["id"],stamp()))
                    return respond(self,200,{"ok":True})
                if p.path=="/api/backup-settings":
                    if u["role"] not in ("admin","principal"):return respond(self,403,{"error":"Yetkiniz yok"})
                    hours=max(1,min(720,int(d.get("interval_hours",24)))); keep=max(2,min(365,int(d.get("keep_count",30))))
                    c.execute("UPDATE backup_settings SET enabled=?,interval_hours=?,keep_count=? WHERE id=1",(1 if d.get("enabled") else 0,hours,keep));return respond(self,200,{"ok":True})
                if p.path=="/api/backup-now":
                    if u["role"] not in ("admin","principal"):return respond(self,403,{"error":"Yetkiniz yok"})
                    backup_database();return respond(self,200,{"ok":True})
                if p.path.startswith("/api/guardians/") and p.path.endswith("/portal"):
                    if u["role"] not in ("admin","principal"):return respond(self,403,{"error":"Veli portalı hesabını yalnızca müdür etkinleştirebilir"})
                    gid=int(p.path.split("/")[3]); guardian=c.execute("SELECT * FROM guardians WHERE id=?",(gid,)).fetchone()
                    if not guardian:raise ValueError("Veli bulunamadı")
                    username=(d.get("username") or "").strip()
                    if len(d.get("password",""))<10:raise ValueError("Parola en az 10 karakter olmalı")
                    c.execute("UPDATE guardians SET portal_enabled=1,portal_username=?,portal_password=? WHERE id=?",(username,pw_hash(d["password"]),gid))
                    c.execute("INSERT INTO users(username,full_name,password,role,guardian_id,created_at) VALUES(?,?,?,?,?,?) ON CONFLICT(username) DO UPDATE SET full_name=excluded.full_name,password=excluded.password,role='parent',guardian_id=excluded.guardian_id,active=1",(username,guardian["full_name"],pw_hash(d["password"]),"parent",gid,stamp()))
                    return respond(self,200,{"ok":True})
                if p.path=="/api/users":
                    if not self.allowed(u,"users"):return respond(self,403,{"error":"Kullanıcı oluşturma yetkiniz yok"})
                    if len(d.get("password",""))<10:raise ValueError("Parola en az 10 karakter olmalı")
                    role=d.get("role")
                    if role not in ("principal","vice_principal","teacher","announcer"):raise ValueError("Geçersiz rol")
                    cur=c.execute("INSERT INTO users(username,full_name,password,role,classroom_id,created_at) VALUES(?,?,?,?,?,?)",(d["username"],d["full_name"],pw_hash(d["password"]),role,d.get("classroom_id") or None,stamp()))
                    if role=="teacher" and d.get("classroom_id"): c.execute("UPDATE classrooms SET teacher_id=? WHERE id=?",(cur.lastrowid,d.get("classroom_id")))
                    log(c,u["id"],"create","user",cur.lastrowid);return respond(self,200,{"id":cur.lastrowid})
            except sqlite3.IntegrityError as e:return respond(self,400,{"error":"Kayıt çakışması veya zorunlu alan eksik: "+str(e)})
            except Exception as e:return respond(self,400,{"error":str(e)})
        return respond(self,404,{"error":"Bulunamadı"})
    def do_PATCH(self):
        p=urlparse(self.path); u=self.user()
        if not u:return respond(self,401,{"error":"Oturum açılmalı"})
        try:d=self.body()
        except Exception as e:return respond(self,400,{"error":str(e)})
        if p.path.startswith("/api/observations/") and p.path.rsplit("/",1)[-1].isdigit():
            if not (self.allowed(u,"observations") or self.allowed(u,"observations_own")):return respond(self,403,{"error":"Yetkiniz yok"})
            oid=int(p.path.rsplit("/",1)[-1])
            with db() as c:
                old=c.execute("SELECT * FROM observations WHERE id=?",(oid,)).fetchone()
                if not old:return respond(self,404,{"error":"Gözlem bulunamadı"})
                if u["role"]=="teacher":
                    st=c.execute("SELECT classroom_id FROM students WHERE id=?",(old["student_id"],)).fetchone()
                    if not st or st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu gözlemi düzenleme yetkiniz yok"})
                fields=["day","area","title","detail","next_step"]
                sets=[];vals=[]
                for k in fields:
                    if k in d:sets.append(k+"=?");vals.append(d[k])
                if sets:c.execute("UPDATE observations SET "+",".join(sets)+" WHERE id=?",vals+[oid])
                log(c,u["id"],"update","observation",oid)
            return respond(self,200,{"ok":True})
        if p.path.startswith("/api/students/"):
            if not self.allowed(u,"students"):return respond(self,403,{"error":"Yetkiniz yok"})
            sid=int(p.path.rsplit("/",1)[-1])
            with db() as c:
                row=c.execute("SELECT id FROM students WHERE id=?",(sid,)).fetchone()
                if not row:return respond(self,404,{"error":"Öğrenci bulunamadı"})
                fields=["school_no","first_name","last_name","birth_date","gender","classroom_id","start_date","status","notes","tc_no","education_year"]
                sets=[]; vals=[]
                for k in fields:
                    if k in d: sets.append(k+"=?"); vals.append(d[k] or None if k=="classroom_id" else d[k])
                if "extra" in d:
                    sets.append("extra_json=?"); vals.append(json.dumps(d["extra"],ensure_ascii=False))
                if "photo_data" in d: 
                    cols={r[1] for r in c.execute("PRAGMA table_info(students)")}
                    if "photo_data" not in cols:c.execute("ALTER TABLE students ADD COLUMN photo_data TEXT")
                    sets.append("photo_data=?");vals.append(d["photo_data"])
                if sets:c.execute("UPDATE students SET "+",".join(sets)+",updated_at=? WHERE id=?",vals+[stamp(),sid])
                log(c,u["id"],"update","student",sid)
            return respond(self,200,{"ok":True})
        if p.path.startswith("/api/documents/") or p.path.startswith("/api/forms/") or p.path.startswith("/api/meetings/"):
            kind=p.path.split("/")[2]; rid=int(p.path.rsplit("/",1)[-1])
            if u["role"] not in ("admin","principal","vice_principal","teacher"):return respond(self,403,{"error":"Yetkiniz yok"})
            with db() as c:
                table_name="documents" if kind=="documents" else "forms" if kind=="forms" else "meetings"
                existing=c.execute(f"SELECT * FROM {table_name} WHERE id=?",(rid,)).fetchone()
                if not existing:return respond(self,404,{"error":"Kayıt bulunamadı"})
                if u["role"]=="teacher" and kind in ("documents","forms") and existing["student_id"]:
                    st=c.execute("SELECT classroom_id FROM students WHERE id=?",(existing["student_id"],)).fetchone()
                    if not st or st["classroom_id"]!=u["classroom_id"]:return respond(self,403,{"error":"Bu kaydı düzenleme yetkiniz yok"})
                if kind=="documents":
                    c.execute("UPDATE documents SET title=?,doc_type=?,day=?,body=? WHERE id=?",(d.get("title","Belge"),d.get("doc_type","Belge"),d.get("day",datetime.date.today().isoformat()),d.get("body",""),rid)); entity="document"
                elif kind=="forms":
                    c.execute("UPDATE forms SET title=?,form_type=?,day=?,payload=? WHERE id=?",(d.get("title","Form"),d.get("form_type","Form"),d.get("day",datetime.date.today().isoformat()),json.dumps(d.get("payload",{}),ensure_ascii=False),rid)); entity="form"
                else:
                    if u["role"]=="teacher":
                        owner=c.execute("SELECT created_by FROM meetings WHERE id=?",(rid,)).fetchone()
                        if not owner or owner["created_by"]!=u["id"]:return respond(self,403,{"error":"Bu toplantıyı düzenleme yetkiniz yok"})
                    c.execute("UPDATE meetings SET title=?,meeting_type=?,day=?,start_time=?,location=?,agenda=?,minutes=?,decisions=?,attendees=?,updated_at=? WHERE id=?",(d.get("title","Toplantı"),d.get("meeting_type","Toplantı"),d.get("day",datetime.date.today().isoformat()),d.get("start_time",""),d.get("location",""),d.get("agenda",""),d.get("minutes",""),d.get("decisions",""),d.get("attendees",""),stamp(),rid));entity="meeting"
                log(c,u["id"],"update",entity,rid)
            return respond(self,200,{"ok":True})
        if p.path.startswith("/api/guardians/") and p.path.rsplit("/",1)[-1].isdigit():
            if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Veli bilgilerini düzenleme yetkiniz yok"})
            gid=int(p.path.rsplit("/",1)[-1])
            with db() as c:
                c.execute("UPDATE guardians SET full_name=?,relation=?,phone=?,email=?,address=? WHERE id=?",(d.get("full_name",""),d.get("relation",""),d.get("phone",""),d.get("email",""),d.get("address",""),gid));log(c,u["id"],"update","guardian",gid)
            return respond(self,200,{"ok":True})
        if p.path.startswith("/api/kvkk/requests/"):
            if u["role"] not in ("admin","principal","vice_principal"):return respond(self,403,{"error":"Yetkiniz yok"})
            rid=p.path.rsplit("/",1)[-1]
            with db() as c:
                c.execute("UPDATE kvkk_requests SET status=?,handled_by=?,handled_at=? WHERE id=?",(d.get("status","İnceleniyor"),u["id"],stamp(),rid));log(c,u["id"],"update_kvkk_request","request",int(rid))
            return respond(self,200,{"ok":True})
        if p.path.startswith("/api/users/"):
            if not self.allowed(u,"users"):return respond(self,403,{"error":"Yetkiniz yok"})
            uid=p.path.rsplit("/",1)[-1]
            with db() as c:c.execute("UPDATE users SET active=? WHERE id=?",(1 if d.get("active") else 0,uid));log(c,u["id"],"update","user",int(uid))
            return respond(self,200,{"ok":True})
        return respond(self,404,{"error":"Bulunamadı"})

def backup_database():
    import shutil
    dest=BASE/"backups"; dest.mkdir(exist_ok=True)
    name="okul360_"+datetime.datetime.now().strftime("%Y%m%d_%H%M%S")+".db"
    target=dest/name
    with db() as c:
        out=sqlite3.connect(str(target))
        try: c.backup(out)
        finally: out.close()
    with db() as c:
        cfg=c.execute("SELECT keep_count FROM backup_settings WHERE id=1").fetchone()
        c.execute("UPDATE backup_settings SET last_run=? WHERE id=1",(stamp(),))
    files=sorted(dest.glob("okul360_*.db"),key=lambda x:x.stat().st_mtime,reverse=True)
    for old in files[(cfg["keep_count"] if cfg else 30):]:
        try: old.unlink()
        except OSError: pass
    return target

def backup_scheduler():
    while True:
        try:
            with db() as c: cfg=c.execute("SELECT * FROM backup_settings WHERE id=1").fetchone()
            if cfg and cfg["enabled"]:
                last=cfg["last_run"]
                due=True
                if last:
                    try: due=(datetime.datetime.now()-datetime.datetime.fromisoformat(last)).total_seconds() >= cfg["interval_hours"]*3600
                    except Exception: due=True
                if due: backup_database()
        except Exception as e: print("Yedekleme uyarısı:",e)
        time.sleep(60)

if __name__=="__main__":
    init()
    threading.Thread(target=backup_scheduler,daemon=True).start()
    print("Okul360 LAN çalışıyor.")
    print(f"Bu bilgisayarda: http://127.0.0.1:{PORT}")
    print("Diğer okul bilgisayarları: http://BU-BILGISAYARIN-IP-ADRESI:"+str(PORT))
    print("Durdurmak için CTRL+C")
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
