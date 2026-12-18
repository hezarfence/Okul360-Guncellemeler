# -*- coding: utf-8 -*-
"""Okul360 25.8.5 - tam ve tutarli manuel yedek."""
from pathlib import Path
import sqlite3, zipfile, datetime, sys

BASE = Path(__file__).resolve().parent
DB = BASE / "data" / "okul360.db"
BACKUPS = BASE / "backups"
KEEP = 30

def main():
    if not DB.exists():
        print("Veritabani bulunamadi:", DB)
        return 2
    BACKUPS.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    target = BACKUPS / f"okul360_tam_USB_{stamp}.zip"
    snapshot = BACKUPS / f".snapshot_{stamp}.db"
    try:
        with sqlite3.connect(str(DB), timeout=30) as src, sqlite3.connect(str(snapshot)) as dst:
            src.backup(dst)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            z.write(snapshot, "data/okul360.db")
            for folder in ("data", "uploads", "documents", "photos", "files"):
                base = BASE / folder
                if not base.exists():
                    continue
                for f in base.rglob("*"):
                    if not f.is_file():
                        continue
                    if folder == "data" and f.resolve() == DB.resolve():
                        continue
                    z.write(f, (Path(folder) / f.relative_to(base)).as_posix())
        # Eski yedekleri sinirla; son 30 tam yedek korunur.
        old = sorted(BACKUPS.glob("okul360_tam_*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
        for f in old[KEEP:]:
            try: f.unlink()
            except OSError: pass
        print("TAM YEDEK BASARILI:", target)
        return 0
    except Exception as exc:
        try: target.unlink(missing_ok=True)
        except Exception: pass
        print("YEDEKLEME HATASI:", exc)
        return 1
    finally:
        try: snapshot.unlink(missing_ok=True)
        except Exception: pass

if __name__ == "__main__":
    raise SystemExit(main())
