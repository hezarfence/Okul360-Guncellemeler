# -*- coding: utf-8 -*-
"""Okul360 USB updater. Backs up user data before applying a validated ZIP payload."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
import zipfile, json, tempfile, shutil, os, re, sqlite3, datetime, subprocess, time

PROTECTED = {"data", "backups", "uploads", "documents", "photos", "files", "AnonsAlicisi", "Gorevli"}

def safe_name(name):
    p = Path(name)
    return not p.is_absolute() and ".." not in p.parts and bool(p.parts)

def make_backup(target):
    db = target / "data" / "okul360.db"
    backup_dir = target / "backups"
    backup_dir.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out = backup_dir / f"okul360_guncelleme_oncesi_{stamp}.zip"
    temp = backup_dir / f".snapshot_{stamp}.db"
    if db.exists():
        with sqlite3.connect(str(db), timeout=30) as src, sqlite3.connect(str(temp)) as dst:
            src.backup(dst)
    try:
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            if temp.exists():
                z.write(temp, "data/okul360.db")
            for folder in ("data", "uploads", "documents", "photos", "files"):
                base = target / folder
                if base.exists():
                    for f in base.rglob("*"):
                        if f.is_file() and not (folder == "data" and f.name == "okul360.db"):
                            z.write(f, (Path(folder) / f.relative_to(base)).as_posix())
    finally:
        temp.unlink(missing_ok=True)
    return out

def stop_apps():
    # Stop only Okul360-owned processes; user data folders are never touched.
    for exe in ("Okul360.exe", "Okul360_Anons_Alicisi.exe"):
        subprocess.run(["taskkill", "/F", "/IM", exe, "/T"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

def main():
    ui = tk.Tk(); ui.withdraw()
    archive = filedialog.askopenfilename(title="Okul360 USB güncelleme ZIP dosyasını seçin",
        filetypes=[("Okul360 güncelleme paketi", "*.zip")])
    if not archive: return
    target = filedialog.askdirectory(title="Okul360 kurulu ana klasörünü seçin (ör. C:\\Okul360)")
    if not target: return
    target = Path(target)
    if not (target / "data").exists() and not (target / "Okul360.exe").exists() and not (target / "app.py").exists():
        messagebox.showerror("Okul360", "Seçilen klasör Okul360 kurulum klasörü gibi görünmüyor.")
        return
    try:
        with zipfile.ZipFile(archive) as z:
            bad = z.testzip()
            if bad: raise ValueError("ZIP doğrulama hatası: " + bad)
            manifest_name = "manifest.json"
            if manifest_name not in z.namelist():
                raise ValueError("Pakette manifest.json bulunamadı. Lütfen USB paket hazırlama aracını kullanın.")
            manifest = json.loads(z.read(manifest_name).decode("utf-8-sig"))
            if manifest.get("product") != "Okul360" or not manifest.get("version"):
                raise ValueError("Güncelleme manifest bilgileri geçersiz.")
            entries = manifest.get("files", [])
            if not entries: raise ValueError("Güncellenecek dosya listesi boş.")
            for item in entries:
                if not safe_name(item): raise ValueError("Güvenli olmayan dosya yolu bulundu.")
                top = Path(item).parts[0]
                if top.lower() in {x.lower() for x in PROTECTED}:
                    raise ValueError("Paket kullanıcı verisi klasörünü değiştirmeye çalışıyor: " + top)
                if item not in z.namelist() and not any(n.startswith(item.rstrip("/") + "/") for n in z.namelist()):
                    raise ValueError("Manifest dosyası ZIP içinde yok: " + item)
            if not messagebox.askyesno("Güncelleme onayı",
                f"Okul360 {manifest.get('version')} güncellemesi uygulanacak.\\n\\n"
                "Önce veritabanı ve kullanıcı dosyaları yedeklenecek.\\n"
                "data, backups ve sınıf eşleştirme ayarlarına dokunulmayacak.\\n\\nDevam edilsin mi?"):
                return
            backup = make_backup(target)
            with tempfile.TemporaryDirectory(prefix="okul360_usb_") as td:
                stage = Path(td) / "payload"; stage.mkdir()
                for item in entries:
                    if item in z.namelist():
                        info = z.getinfo(item)
                        if info.is_dir(): continue
                        dest = stage / item
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        with z.open(item) as src, open(dest, "wb") as dst: shutil.copyfileobj(src, dst)
                    else:
                        prefix = item.rstrip("/") + "/"
                        for name in z.namelist():
                            if name.startswith(prefix):
                                rel = name[len(prefix):]
                                if not rel: continue
                                if not safe_name(rel): raise ValueError("Güvenli olmayan alt yol.")
                                dest = stage / item / rel
                                if name.endswith("/"): dest.mkdir(parents=True, exist_ok=True)
                                else:
                                    dest.parent.mkdir(parents=True, exist_ok=True)
                                    with z.open(name) as src, open(dest, "wb") as dst: shutil.copyfileobj(src, dst)
                stop_apps()
                old_root = Path(td) / "old_files"
                old_root.mkdir()
                existed = set()
                for item in entries:
                    dst = target / item
                    if dst.exists():
                        existed.add(item)
                        old = old_root / item
                        if dst.is_dir(): shutil.copytree(dst, old)
                        else:
                            old.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(dst, old)
                try:
                    for item in entries:
                        src = stage / item
                        dst = target / item
                        if src.is_dir():
                            if dst.exists(): shutil.copytree(src, dst, dirs_exist_ok=True)
                            else: shutil.copytree(src, dst)
                        elif src.exists():
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, dst)
                except Exception:
                    # Restore pre-update application files if any copy fails.
                    for item in entries:
                        dst = target / item
                        old = old_root / item
                        if item in existed and old.exists():
                            if dst.is_dir(): shutil.rmtree(dst)
                            elif dst.exists(): dst.unlink()
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            if old.is_dir(): shutil.copytree(old, dst)
                            else: shutil.copy2(old, dst)
                        elif item not in existed and dst.exists():
                            if dst.is_dir(): shutil.rmtree(dst)
                            else: dst.unlink()
                    raise
            msg = f"Güncelleme tamamlandı.\\nSürüm: {manifest['version']}\\nÖnceki tam yedek: {backup}"
            if (target / "Okul360.exe").exists() and messagebox.askyesno("Okul360", msg + "\\n\\nSunucu şimdi başlatılsın mı?"):
                os.startfile(str(target / "Okul360.exe"))
            else:
                messagebox.showinfo("Okul360", msg + "\\n\\nSunucuyu normal başlatma kısayolundan açabilirsiniz.")
    except Exception as exc:
        messagebox.showerror("Güncelleme başarısız", f"{exc}\\n\\nGüncelleme öncesi yedek korunmuştur. Dosyaları silmeyin; destek almadan tekrar denemeyin.")

if __name__ == "__main__":
    main()
