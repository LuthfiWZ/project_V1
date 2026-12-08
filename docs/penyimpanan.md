# Penyimpanan Data

Sejak Hari 23, tugas disimpan di database **SQLite**, bukan lagi file JSON.

## Lokasi file
| File | Fungsi |
|---|---|
| `data/tasks.db` | Database SQLite berisi semua tugas (tidak masuk git) |
| `data/tasks.json` | Data lama, hanya dibaca satu kali saat migrasi |
| `data/app.log` | Catatan kejadian aplikasi (tidak masuk git) |

## Cara kerja
- Saat program dibuka, `tasks.mulai()` menyambung ke `data/tasks.db`.
  Tabel `tugas` dibuat otomatis kalau belum ada.
- Setiap tambah, ubah, tandai selesai, dan hapus langsung ditulis ke database.
- Daftar tugas juga disalin ke memori (`tasks.daftar_tugas`) supaya tampilan,
  filter, dan pencarian tetap cepat. Salinan ini selalu diperbarui bersamaan
  dengan database.

## Migrasi dari JSON
Saat pertama kali dibuka, data di `data/tasks.json` dipindahkan ke database.
Aturannya:
- id lama dipertahankan, jadi alamat `/tugas/<id>` tidak berubah.
- Data yang tidak valid (misalnya deadline salah format) dilewati dan dicatat di log.
- Migrasi hanya berjalan **sekali**. Penandanya adalah `PRAGMA user_version = 1`
  di database. Tanpa penanda ini, tugas yang sudah dihapus bisa muncul lagi
  dari JSON lama setiap program dibuka.
- File JSON tidak diubah atau dihapus.

## Perilaku id
Tabel memakai `AUTOINCREMENT`, jadi id yang sudah dihapus **tidak pernah dipakai
ulang**, bahkan setelah program dibuka ulang.

## Pencarian dan filter
`tasks.cari_tugas()` dan `tasks.filter_tugas()` dikerjakan oleh database lewat
`database.cari()` dan `database.saring()`, jadi API `GET /tugas` ikut memakai SQL.
Nilai dari pengguna selalu dikirim sebagai parameter (`?`), tidak pernah
disambung ke teks SQL, jadi aman dari SQL injection. Pencarian memakai
`instr()` supaya karakter `%` dan `_` dicari apa adanya.

Perubahan perilaku sejak Hari 26: pengabaian huruf besar/kecil kini hanya
berlaku untuk huruf A-Z biasa (batasan bawaan SQLite). Sebelumnya, pencarian
di memori juga menyamakan huruf beraksen seperti `Ö` dan `ö`.

## Mengosongkan data (untuk percobaan)
Hentikan program dan server, lalu hapus file database:
```powershell
Remove-Item data\tasks.db -ErrorAction SilentlyContinue
```
Perhatian: kalau `data/tasks.json` masih berisi tugas, isinya akan dimigrasikan
lagi saat program dibuka berikutnya, karena database baru belum punya penanda
migrasi. Kosongkan JSON juga kalau tidak mau data lama kembali:
```bash
python -c "open('data/tasks.json','w',encoding='utf-8').write('[]')"
```