"""Isolated API integration tests for Okul360 25.8.3. Never touches a real school DB."""
import json, tempfile, threading, urllib.request, urllib.error
from pathlib import Path
import app

root=Path(tempfile.mkdtemp(prefix='okul360_2583_test_'))
app.BASE=root; app.DB=root/'data'/'okul360.db'; app.SESSIONS={}; app.init()
with app.db() as c:
    c.execute("INSERT INTO users(username,full_name,password,role,created_at) VALUES(?,?,?,?,?)",('admin','Test Yönetici',app.pw_hash('TestPassword123!'),'admin',app.stamp()))
    c.execute("INSERT INTO users(username,full_name,password,role,created_at) VALUES(?,?,?,?,?)",('teacher','Test Öğretmen',app.pw_hash('TestPassword123!'),'teacher',app.stamp()))
server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
def req(path,method='GET',data=None,cookie=None):
    headers={}
    if data is not None: headers['Content-Type']='application/json'
    if cookie: headers['Cookie']=cookie
    request=urllib.request.Request(base+'/api'+path,data=json.dumps(data).encode() if data is not None else None,headers=headers,method=method)
    try:
        with urllib.request.urlopen(request) as response:return response.status,json.loads(response.read()),response.headers
    except urllib.error.HTTPError as error:return error.code,json.loads(error.read()),error.headers
try:
    code,_,headers=req('/login','POST',{'username':'admin','password':'TestPassword123!'})
    assert code==200
    cookie=headers.get('Set-Cookie').split(';')[0]
    assert req('/school-settings','POST',{'school_name':'Test Anaokulu','education_year':'2026-2027','logo_data':''},cookie)[0]==200
    assert req('/school-settings','GET',cookie=cookie)[1]['school_name']=='Test Anaokulu'
    assert req('/classrooms','POST',{'name':'A Şubesi','age_group':'5 yaş'},cookie)[0]==200
    with app.db() as c:
        cid=c.execute("SELECT id FROM classrooms WHERE name='A Şubesi'").fetchone()[0]
        sid=c.execute("INSERT INTO students(first_name,last_name,classroom_id,status,created_at,updated_at) VALUES('Ada','Yılmaz',?,'Aktif',?,?)",(cid,app.stamp(),app.stamp())).lastrowid
    assert req('/call-group','POST',{'student_id':sid,'session_name':'Sabahçı'},cookie)[0]==200
    assert req('/call-board','GET',cookie=cookie)[1][0]['session_name']=='Sabahçı'
    assert req('/staff/2','POST',{'full_name':'Test Öğretmen','classroom_id':cid,'title':'Okul öncesi öğretmeni'},cookie)[0]==200
    assert req('/staff-shift','POST',{'user_id':2,'session_name':'Öğlenci'},cookie)[0]==200
    staff_rows=req('/staff','GET',cookie=cookie)[1]
    assert next(x for x in staff_rows if x['id']==2)['session_name']=='Öğlenci'
    with app.db() as c:
        inherited=c.execute("INSERT INTO students(first_name,last_name,classroom_id,status,created_at,updated_at) VALUES('Vardiya','Miras',?,'Aktif',?,?)",(cid,app.stamp(),app.stamp())).lastrowid
    board={x['id']:x for x in req('/call-board','GET',cookie=cookie)[1]}
    assert board[inherited]['session_name']=='Öğlenci'
    assert req('/update-check','GET',cookie=cookie)[1]['version']==app.APP_VERSION
    # Successful undo only removes rows belonging to the selected import batch.
    with app.db() as c:
        batch=c.execute('INSERT INTO student_import_batches(created_by,created_at,created_count) VALUES(?,?,1)',(1,app.stamp())).lastrowid
        imported=c.execute("INSERT INTO students(first_name,last_name,status,created_at,updated_at,import_batch_id) VALUES('İçe','Aktarım','Aktif',?,?,?)",(app.stamp(),app.stamp(),batch)).lastrowid
    assert req('/import/undo','POST',{},cookie)[0]==200
    with app.db() as c: assert not c.execute('SELECT 1 FROM students WHERE id=?',(imported,)).fetchone()
    # A student with later records is protected; no partial deletion is allowed.
    with app.db() as c:
        batch=c.execute('INSERT INTO student_import_batches(created_by,created_at,created_count) VALUES(?,?,1)',(1,app.stamp())).lastrowid
        protected=c.execute("INSERT INTO students(first_name,last_name,status,created_at,updated_at,import_batch_id) VALUES('Korunan','Öğrenci','Aktif',?,?,?)",(app.stamp(),app.stamp(),batch)).lastrowid
        c.execute("INSERT INTO attendance(student_id,day,status,created_at) VALUES(?,?,?,?)",(protected,'2026-12-18','Geldi',app.stamp()))
    code,_,_=req('/import/undo','POST',{},cookie)
    assert code==400
    with app.db() as c: assert c.execute('SELECT 1 FROM students WHERE id=?',(protected,)).fetchone()
    code,_,headers=req('/logout','POST',{},cookie)
    assert code==200 and 'Max-Age=0' in headers.get('Set-Cookie','')
    assert req('/me','GET',cookie=cookie)[0]==401
    print('OK: logout, school settings, classroom save, student announcement group, teacher shift, update check, safe import undo')
finally:
    server.shutdown(); server.server_close()
