## GET /tugas
Mengembalikan semua tugas, atau sebagian saja kalau memakai query string.

Query string (semua opsional, kalau lebih dari satu maka semuanya harus cocok):

| Parameter | Contoh | Keterangan |
|---|---|---|
| `kategori` | `?kategori=Basis Data` | Nama mata kuliah, huruf besar/kecil diabaikan |
| `prioritas` | `?prioritas=tinggi` | `tinggi`, `sedang`, atau `rendah` |
| `status` | `?status=belum` | `selesai` atau `belum` |
| `q` | `?q=laporan` | Kata yang dicari di judul, huruf besar/kecil diabaikan |

Contoh gabungan: `/tugas?status=belum&prioritas=tinggi&q=laporan`

Respons `200 OK`:
```json
[
  {
    "id": 1,
    "judul": "Laporan Basis Data",
    "kategori": "Basis Data",
    "prioritas": "tinggi",
    "deadline": "2026-11-30",
    "selesai": false
  }
]
```
Kalau tidak ada tugas yang cocok, hasilnya `[]`.

Respons `400 Bad Request` kalau `prioritas` atau `status` bukan salah satu nilai di atas:
```json
{"error": "Status harus selesai atau belum."}
```