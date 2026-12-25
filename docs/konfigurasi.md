# Konfigurasi

Pengaturan dibaca dari environment variable. Kalau tidak diisi, nilai bawaan
dipakai, jadi aplikasi berjalan seperti biasa tanpa pengaturan apa pun.

| Variabel | Bawaan | Fungsi |
|---|---|---|
| `TASKS_PORT` | `5000` | Port server (`python -m src.api`), angka 1-65535 |
| `TASKS_DB` | `data/tasks.db` | Lokasi file database SQLite |

Kalau `TASKS_PORT` bukan angka yang valid, server berhenti dengan pesan
kesalahan sebelum dijalankan.

## Contoh (PowerShell)
```powershell
$env:TASKS_PORT = "8080"
$env:TASKS_DB = "D:\data\tugas.db"
python -m src.api
```
Variabel hanya berlaku di jendela terminal itu. Untuk menghapusnya:
```powershell
Remove-Item Env:TASKS_PORT, Env:TASKS_DB
```

## Contoh (Linux/macOS)
```bash
TASKS_PORT=8080 TASKS_DB=/var/data/tugas.db python -m src.api
```

## Catatan
- Folder tempat `TASKS_DB` berada dibuat otomatis kalau belum ada.
- Database baru di lokasi lain dianggap belum pernah dimigrasi, jadi isi
  `data/tasks.json` (kalau ada) akan disalin ke sana saat pertama kali dibuka.
- Perintah `python -m src.main` juga memakai `TASKS_DB`.