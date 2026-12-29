# Panduan Deploy

Aplikasi dijalankan oleh gunicorn memakai `Procfile`. Langkah di bawah
bersifat umum untuk platform yang membaca `Procfile` (misalnya Render atau
Railway). Tampilan menu tiap platform bisa berubah, jadi cek dokumentasi
resminya untuk detailnya.

## Yang dibutuhkan
| Variabel | Wajib | Keterangan |
|---|---|---|
| `TASKS_PASSWORD` | ya | Kata sandi login. Server menolak start kalau kosong |
| `TASKS_SECRET` | ya | Teks acak panjang untuk tanda tangan cookie sesi |
| `TASKS_DB` | disarankan | Lokasi database di disk yang permanen (lihat bawah) |
| `PORT` | otomatis | Diisi oleh platform |

Membuat `TASKS_SECRET`:
```
python -c "import secrets; print(secrets.token_hex(32))"
```
Jangan pernah menyimpan nilai kata sandi atau kunci di git.

## Langkah umum
1. Pastikan semua perubahan sudah di-push ke GitHub dan workflow hijau.
2. Buat layanan web baru di platform dan hubungkan ke repo ini.
3. Build command: `pip install -r requirements.txt`
4. Start command: isi baris setelah `web:` di `Procfile` (kalau platform tidak
   membacanya otomatis).
5. Isi variabel di tabel di atas lewat menu environment platform.
6. Deploy, lalu buka alamat yang diberikan. Halaman login harus muncul.

## Penting: penyimpanan data
Database adalah file SQLite. Banyak platform (terutama paket gratis) memakai
disk sementara yang **dihapus setiap deploy ulang atau restart**, sehingga
semua tugas hilang. Supaya data bertahan:
- pasang disk permanen di platform, lalu arahkan `TASKS_DB` ke path di disk
  itu (misalnya `/data/tasks.db`), atau
- terima bahwa data bersifat sementara (cukup untuk demo).

## Batasan
- Satu worker dan satu thread. Cukup untuk pemakaian pribadi, belum untuk
  banyak pengguna bersamaan.
- Belum ada pembatasan percobaan login. Pasang kata sandi yang panjang.
- Platform biasanya menyediakan HTTPS. Pastikan hanya alamat `https://` yang
  dipakai.

## Menjalankan secara lokal tanpa gunicorn
```
python -m src.api
```
(gunicorn tidak berjalan di Windows.)