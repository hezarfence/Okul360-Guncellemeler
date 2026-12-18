# -*- coding: utf-8 -*-
"""Create a USB update ZIP from a freshly built Okul360 distribution folder."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox
import zipfile, json, datetime

EXCLUDE = {"data","backups","uploads","documents","photos","files","AnonsAlicisi","Gorevli",
           "__pycache__","build","installer_output",".git"}
def main():
    ui=tk.Tk(); ui.withdraw()
    source=filedialog.askdirectory(title="Yeni Okul360 derleme klasörünü seçin (dist içindeki Okul360 klasörü)")
    if not source: return
    version=simpledialog.askstring("Sürüm","Güncelleme sürümü (ör. 25.8.6):",initialvalue="25.8.6")
    if not version: return
    if not all(c.isalnum() or c in "._-" for c in version):
        messagebox.showerror("Okul360","Sürüm metni geçersiz."); return
    src=Path(source)
    files=[]
    for p in src.rglob("*"):
        if not p.is_file(): continue
        rel=p.relative_to(src)
        if any(part in EXCLUDE for part in rel.parts): continue
        if rel.parts[0].lower() in {"data","backups","uploads","documents","photos","files"}: continue
        files.append(rel.as_posix())
    if not files:
        messagebox.showerror("Okul360","Seçilen klasörde güncellenecek dosya bulunamadı."); return
    # Keep source root's relative paths. Runtime root contents are installed into selected target root.
    out=filedialog.asksaveasfilename(title="USB güncelleme paketini kaydet",defaultextension=".zip",
        initialfile=f"Okul360_USB_Guncelleme_{version}.zip",filetypes=[("ZIP","*.zip")])
    if not out: return
    manifest={"product":"Okul360","version":version,"created_at":datetime.datetime.now().isoformat(timespec="seconds"),
              "files":files,"note":"User data folders are excluded."}
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        z.writestr("manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2))
        for rel in files: z.write(src/Path(rel),rel)
    messagebox.showinfo("Okul360",f"USB güncelleme paketi hazır:\\n{out}\\n\\nBu ZIP dosyasını USB belleğe kopyalayın.")
if __name__=="__main__": main()
