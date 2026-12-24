# Dokumentasi Halaman Web

Halaman web memakai server yang sama dengan API (`python -m src.api`),
alamat lokalnya http://127.0.0.1:5000/. Endpoint JSON dijelaskan terpisah di
[api.md](api.md).

Semua aksi yang mengubah data memakai method POST, lalu diarahkan kembali
(status 303) ke halaman daftar. Dengan begitu menekan refresh tidak
mengulang aksi. File tampilan (CSS) disajikan dari `/static/style.css`.

## GET /
Menampilkan form tambah tugas, form pencarian/filter, dan tabel tugas.

Query string (semua opsional, kalau lebih dari satu maka semuanya harus cocok):

| Parameter | Contoh | Keterangan |
|---|---|---|
| `q` | `?q=laporan` | Kata yang dicari di judul |
| `kategori` | `?kategori=Basis Data` | Nama mata kuliah |
| `prioritas` | `?prioritas=tinggi` | `tinggi`, `sedang`, atau `rendah` |
| `status` | `?status=belum` | `selesai` atau `belum` |
| `pesan` | `?pesan=ditambah` | Kode pesan, lihat bagian "Kode pesan" |

- `200 OK`: halaman daftar. Kalau `prioritas` atau `status` bukan salah satu
  nilai di atas, filter itu diabaikan dan halaman menampilkan pesan galat.
- Kalau tidak ada tugas yang cocok dengan filter, tampil pesan
  "Tidak ada tugas yang cocok."

## POST /tambah
Menambah tugas dari form di halaman utama.

Field form: `judul`, `deadline`, `kategori`, `prioritas`.

- `303 See Other`: berhasil, kembali ke `/?pesan=ditambah`.
- `400 Bad Request`: input tidak valid. Halaman tampil lagi dengan pesan
  galat dan isian tetap terisi.

## POST /selesai/{id}
Menandai tugas selesai.

- `303 See Other`: kembali ke `/?pesan=selesai`, atau
  `/?pesan=tidak_ditemukan` kalau id tidak ada.

## POST /hapus/{id}
Menghapus tugas. Browser meminta konfirmasi lebih dulu.

- `303 See Other`: kembali ke `/?pesan=dihapus`, atau
  `/?pesan=tidak_ditemukan` kalau id tidak ada.

## GET /ubah/{id}
Menampilkan form ubah yang sudah terisi data tugas.

- `200 OK`: halaman form ubah.
- `303 See Other`: kembali ke `/?pesan=tidak_ditemukan` kalau id tidak ada.

## POST /ubah/{id}
Menyimpan perubahan judul, deadline, mata kuliah, dan prioritas. Status
selesai tidak berubah lewat form ini.

Field form: `judul`, `deadline`, `kategori`, `prioritas`.

- `303 See Other`: berhasil, kembali ke `/?pesan=diubah`. Kalau id tidak ada,
  kembali ke `/?pesan=tidak_ditemukan`.
- `400 Bad Request`: input tidak valid. Tidak ada field yang berubah, dan
  isian tetap terisi di form.

## Aturan validasi form
Aturannya sama untuk form tambah dan form ubah.

| Field | Aturan |
|---|---|
| `judul` | Wajib, spasi di awal dan akhir dibuang, tidak boleh kosong |
| `deadline` | Wajib, format `YYYY-MM-DD`, tanggalnya harus ada di kalender |
| `kategori` | Opsional |
| `prioritas` | `tinggi`, `sedang`, atau `rendah`. Kosong dianggap `sedang` |

## Kode pesan
Halaman utama hanya menampilkan pesan dari kode yang dikenal. Teks
sembarang di URL tidak pernah ditampilkan.

| Kode | Jenis | Pesan |
|---|---|---|
| `ditambah` | sukses | Tugas berhasil ditambahkan. |
| `diubah` | sukses | Tugas berhasil diubah. |
| `selesai` | sukses | Tugas ditandai selesai. |
| `dihapus` | sukses | Tugas berhasil dihapus. |
| `tidak_ditemukan` | galat | Tugas tidak ditemukan. |

## Penanda deadline
Tugas yang belum selesai diberi lencana di sel deadline:

- **Terlambat**: deadline sudah lewat.
- **Segera**: deadline hari ini sampai 3 hari lagi.

Tugas yang sudah selesai tidak diberi lencana. Penanda hanya ada di tampilan
web dan tidak ikut disimpan atau muncul di JSON.

## Keamanan
- Semua teks dari pengguna di-escape oleh template, jadi tidak dijalankan
  sebagai HTML atau JavaScript.
- Aplikasi dirancang untuk dipakai lokal dan belum punya perlindungan CSRF
  maupun login. Keduanya perlu ditambahkan sebelum dipublikasikan.