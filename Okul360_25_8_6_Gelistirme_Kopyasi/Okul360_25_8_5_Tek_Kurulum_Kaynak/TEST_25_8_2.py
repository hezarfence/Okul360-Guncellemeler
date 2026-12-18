import ast, tempfile
from pathlib import Path
import app
base=Path(tempfile.mkdtemp()); app.BASE=base; app.DB=base/'data'/'okul360.db'; app.init()
with app.db() as c:
    names={r['name'] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {'shared_files','staff_messages','students','users'} <= names
    assert c.execute('SELECT COUNT(*) FROM backup_settings').fetchone()[0] == 1
source=Path(__file__).with_name('app.py').read_text(encoding='utf-8'); ast.parse(source)
html=Path(__file__).with_name('static').joinpath('index.html').read_text(encoding='utf-8')
for token in ('student-import','archive','communications','voice-settings','importStudentsNow','preferredAnnouncementVoice'):
    assert token in html, token
assert Path(__file__).with_name('static').joinpath('Okul360_Ogrenci_Aktarim_Sablonu.xlsx').exists()
assert Path(__file__).with_name('static').joinpath('Okul360_Ogrenci_Word_Sablonu.docx').exists()
print('OK: veritabanı tabloları, Python sözdizimi, yeni arayüz bölümleri ve aktarım şablonları')

# 25.8.2 sınıf oluşturma API kontrolü: arayüz POST /api/classrooms çağırır.
app_source = (Path(__file__).resolve().parent / 'app.py').read_text(encoding='utf-8')
assert 'if p.path=="/api/classrooms":' in app_source
assert 'INSERT INTO classrooms(name,age_group,created_at)' in app_source
print('OK: sınıf oluşturma POST /api/classrooms uç noktası mevcut')
