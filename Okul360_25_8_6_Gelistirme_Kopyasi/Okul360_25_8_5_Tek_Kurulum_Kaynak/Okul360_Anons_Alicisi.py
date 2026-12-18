# Okul360 Windows Anons Alıcısı
# Sınıf bilgisayarı açıldığında çalışır; eşleştirilmiş cihaz anahtarıyla çağrıları alır.
import base64, io, json, os, queue, socket, subprocess, threading, time, uuid, urllib.request, urllib.error, urllib.parse
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog
from PIL import Image, ImageTk

APP_DIR = Path(os.environ.get('APPDATA', str(Path.home()))) / 'Okul360Anons'
CONFIG = APP_DIR / 'config.json'
POLL_SECONDS = 2


def request_json(url, payload=None, timeout=8):
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers={'Content-Type': 'application/json; charset=utf-8'})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode('utf-8'))


def discover_server(timeout=5.0):
    """Find Okul360 on the local network using UDP broadcast."""
    message = b"OKUL360_DISCOVER_V1"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(0.8)
        sock.bind(("", 0))
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                sock.sendto(message, ("255.255.255.255", 8766))
                data, _ = sock.recvfrom(1024)
                result = json.loads(data.decode("utf-8"))
                url = result.get("url", "").rstrip("/")
                if result.get("service") == "OKUL360_ANONS" and url.startswith("http://"):
                    # Confirm the advertised address is actually serving Okul360.
                    request_json(url + "/api/status", timeout=2)
                    return url
            except socket.timeout:
                continue
            except Exception:
                continue
        return None
    finally:
        sock.close()


def speak_name(name):
    # Windows'un yerleşik konuşma motorunu kullanır; tarayıcı iznine ihtiyaç duymaz.
    script = "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate=0; $s.Speak($env:OKUL360_SPEAK_TEXT); $s.Dispose()"
    env = os.environ.copy()
    env['OKUL360_SPEAK_TEXT'] = name
    try:
        subprocess.Popen(['powershell.exe', '-NoProfile', '-NonInteractive', '-WindowStyle', 'Hidden', '-Command', script],
                         env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


class Receiver:
    def __init__(self, root):
        self.root = root
        self.root.title('Okul360 - Sınıf Anons Alıcısı')
        self.root.geometry('760x560')
        self.root.minsize(560, 420)
        self.root.configure(bg='#f4f6fa')
        self.config = self.load_config()
        self.config.setdefault('device_uid', uuid.uuid4().hex)
        self.device_uid = self.config['device_uid']
        self.events = queue.Queue()
        self.last_call_id = None
        self.current_call = None
        self.photo_ref = None
        self.busy = False
        self.build_ui()
        self.save_config()
        self.presence_stop = threading.Event()
        threading.Thread(target=self.presence_loop, daemon=True).start()
        if not self.config.get('token'):
            self.root.after(300, self.setup_pairing)
        else:
            self.root.after(500, self.poll)

    def load_config(self):
        try:
            return json.loads(CONFIG.read_text(encoding='utf-8'))
        except Exception:
            return {}

    def save_config(self):
        APP_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(self.config, ensure_ascii=False, indent=2), encoding='utf-8')

    def build_ui(self):
        self.header = tk.Label(self.root, text='OKUL360  |  SINIF ANONS ALICISI', bg='#263b63', fg='white',
                               font=('Segoe UI', 17, 'bold'), pady=14)
        self.header.pack(fill='x')
        self.status = tk.Label(self.root, text='Bağlantı hazırlanıyor...', bg='#f4f6fa', fg='#53627a',
                               font=('Segoe UI', 11), pady=10)
        self.status.pack(fill='x')
        self.photo = tk.Label(self.root, text='Çağrı bekleniyor', bg='white', fg='#64748b',
                              font=('Segoe UI', 20), width=34, height=12, relief='flat')
        self.photo.pack(padx=20, pady=10, fill='both', expand=True)
        self.name = tk.Label(self.root, text='', bg='#f4f6fa', fg='#17233c', font=('Segoe UI', 25, 'bold'))
        self.name.pack(pady=(8, 0))
        self.classroom = tk.Label(self.root, text='', bg='#f4f6fa', fg='#53627a', font=('Segoe UI', 15))
        self.classroom.pack(pady=4)
        actions = tk.Frame(self.root, bg='#f4f6fa')
        actions.pack(pady=12)
        self.ack = tk.Button(actions, text='ÖĞRENCİ TESLİM EDİLDİ', command=self.acknowledge,
                             bg='#315efb', fg='white', font=('Segoe UI', 11, 'bold'), padx=18, pady=10, state='disabled')
        self.ack.pack(side='left', padx=6)
        tk.Button(actions, text='Yeniden seslendir', command=self.repeat, bg='#e8edff', fg='#263b63',
                  font=('Segoe UI', 10), padx=14, pady=10).pack(side='left', padx=6)
        tk.Button(actions, text='Bağlantı ayarları', command=self.setup_pairing, bg='#e8edff', fg='#263b63',
                  font=('Segoe UI', 10), padx=14, pady=10).pack(side='left', padx=6)

    def setup_pairing(self):
        self.status.config(text='Okul360 sunucusu yerel ağda aranıyor...')
        # Önce otomatik keşif; kayıtlı adres yalnızca keşif başarısızsa denenir.
        server = discover_server(timeout=5.0)
        if not server and self.config.get('server'):
            try:
                request_json(self.config['server'].rstrip('/') + '/api/status', timeout=3)
                server = self.config['server'].rstrip('/')
            except Exception:
                server = None
        if not server:
            messagebox.showinfo('Otomatik arama', 'Sunucu otomatik bulunamadı. Ana bilgisayarın açık, aynı yerel ağda ve Okul360 hizmetinin çalışır durumda olduğundan emin olun. Sunucu adresini elle girebilirsiniz.', parent=self.root)
            server = simpledialog.askstring('Okul360 bağlantısı', 'Okul360 sunucu adresi (ör. http://192.168.1.20:8765):',
                                            initialvalue=self.config.get('server', ''), parent=self.root)
            if not server:
                self.status.config(text='Sunucu bulunamadı; bağlantı kurulmadı.')
                return
        server = server.strip().rstrip('/')
        if not server.startswith(('http://', 'https://')):
            messagebox.showerror('Adres hatası', 'Adres http:// veya https:// ile başlamalıdır.', parent=self.root)
            return
        try:
            request_json(server + '/api/status', timeout=4)
        except Exception as exc:
            messagebox.showerror('Sunucuya ulaşılamadı', 'Girilen adreste Okul360 yanıt vermiyor. Adresi ve ağ bağlantısını kontrol edin.\\n\\n' + str(exc), parent=self.root)
            return
        self.config['server'] = server
        if self.config.get('token'):
            try:
                request_json(server + '/api/device-heartbeat', {
                    'token': self.config['token'], 'device_uid': self.device_uid,
                    'device_name': os.environ.get('COMPUTERNAME', 'Sınıf bilgisayarı')})
                self.save_config()
                self.status.config(text=f"Bağlantı yenilendi: {self.config.get('classroom', 'Sınıf')} · Çağrı dinleniyor")
                self.last_call_id = None
                self.poll()
                return
            except Exception:
                self.config.pop('token', None)
        code = simpledialog.askstring('Sınıf eşleştirme', 'Yönetim ekranında bu bilgisayar için üretilen tek kullanımlık kod:', parent=self.root)
        if not code:
            self.status.config(text='Eşleştirme kodu girilmedi.')
            return
        try:
            result = request_json(server + '/api/device-pair', {
                'pairing_code': code.strip(), 'device_uid': self.device_uid,
                'device_name': os.environ.get('COMPUTERNAME', 'Sınıf bilgisayarı')})
            self.config = {'server': server, 'token': result['token'],
                           'classroom': result.get('classroom', ''), 'device_uid': self.device_uid}
            self.save_config()
            self.status.config(text=f"Bağlandı: {self.config['classroom']} · Otomatik çağrı dinleniyor")
            self.last_call_id = None
            self.poll()
        except Exception as exc:
            messagebox.showerror('Eşleştirme başarısız', str(exc), parent=self.root)
            self.status.config(text='Eşleştirme yapılamadı. Sunucu adresini ve kodu kontrol edin.')

    def presence_loop(self):
        """Reports a stable device identity to the server for discovery and online status."""
        while not self.presence_stop.is_set():
            try:
                server = (self.config.get('server') or '').rstrip('/')
                if not server:
                    server = discover_server(timeout=3.0) or ''
                    if server:
                        self.config['server'] = server
                        self.save_config()
                if server:
                    payload = {'device_uid': self.device_uid,
                               'device_name': os.environ.get('COMPUTERNAME', 'Sınıf bilgisayarı')}
                    if self.config.get('token'):
                        payload['token'] = self.config['token']
                        request_json(server + '/api/device-heartbeat', payload, timeout=5)
                    else:
                        request_json(server + '/api/device-presence', payload, timeout=5)
            except Exception:
                # Sunucu IP'si değişmiş olabilir; sonraki turda UDP keşfini yeniden dene.
                self.config.pop('server', None)
            self.presence_stop.wait(15)

    def poll(self):
        if self.busy:
            self.root.after(POLL_SECONDS * 1000, self.poll)
            return
        if not self.config.get('token') or not self.config.get('server'):
            self.status.config(text='Bağlantı kurulmamış. Bağlantı ayarlarını tamamlayın.')
            return
        self.busy = True
        threading.Thread(target=self.fetch_call, daemon=True).start()
        self.root.after(POLL_SECONDS * 1000, self.poll)

    def fetch_call(self):
        try:
            url = self.config['server'] + '/api/device-call-active?token=' + urllib.parse.quote(self.config['token'])
            data = request_json(url)
            self.events.put(('ok', data))
        except Exception as exc:
            self.events.put(('error', str(exc)))
        self.root.after(0, self.process_events)

    def process_events(self):
        self.busy = False
        try:
            kind, payload = self.events.get_nowait()
        except queue.Empty:
            return
        if kind == 'error':
            self.status.config(text='Sunucuya ulaşılamıyor; yeniden bağlanmayı deniyor...')
            return
        self.status.config(text=f"Bağlantı etkin · {self.config.get('classroom', 'Sınıf')} · Çağrı bekleniyor")
        call = payload.get('call')
        if not call:
            self.current_call = None
            self.ack.config(state='disabled')
            self.name.config(text='')
            self.classroom.config(text='')
            self.photo.config(image='', text='Çağrı bekleniyor')
            self.photo_ref = None
            return
        self.current_call = call
        self.name.config(text=f"{call.get('first_name','')} {call.get('last_name','')}")
        self.classroom.config(text=call.get('classroom') or self.config.get('classroom', ''))
        self.ack.config(state='normal')
        self.show_photo(call.get('photo_data') or '')
        if call.get('id') != self.last_call_id:
            self.last_call_id = call.get('id')
            speak_name(f"{call.get('first_name','')} {call.get('last_name','')}".strip())

    def show_photo(self, data):
        try:
            raw = data.split(',', 1)[1] if data.startswith('data:') else data
            image = Image.open(io.BytesIO(base64.b64decode(raw)))
            image.thumbnail((660, 340))
            self.photo_ref = ImageTk.PhotoImage(image)
            self.photo.config(image=self.photo_ref, text='')
        except Exception:
            self.photo.config(image='', text='Öğrenci fotoğrafı gösterilemiyor')
            self.photo_ref = None

    def repeat(self):
        if self.current_call:
            speak_name(f"{self.current_call.get('first_name','')} {self.current_call.get('last_name','')}".strip())

    def acknowledge(self):
        if not self.current_call:
            return
        try:
            request_json(self.config['server'] + '/api/device-call-ack',
                         {'call_id': self.current_call['id'], 'token': self.config['token']})
            self.current_call = None
            self.ack.config(state='disabled')
            self.name.config(text='')
            self.classroom.config(text='')
            self.photo.config(image='', text='Çağrı bekleniyor')
            self.photo_ref = None
            self.last_call_id = None
            self.status.config(text='Öğrenci teslim edildi olarak işaretlendi.')
        except Exception as exc:
            messagebox.showerror('İşlem yapılamadı', str(exc), parent=self.root)


def main():
    root = tk.Tk()
    Receiver(root)
    root.mainloop()

if __name__ == '__main__':
    main()
