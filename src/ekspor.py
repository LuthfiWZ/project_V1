"""Ekspor tugas ke format CSV."""

import csv
import io

HEADER = ("No", "Judul", "Mata kuliah", "Prioritas", "Deadline", "Status")

# Sel yang diawali karakter ini bisa dianggap rumus oleh Excel/Sheets
AWAL_BERBAHAYA = ("=", "+", "-", "@", "\t", "\r", "\n")


def amankan_sel(nilai):
    """Kembalikan teks sel; beri awalan ' kalau berpotensi dibaca sebagai rumus."""
    teks = str(nilai)
    if teks.startswith(AWAL_BERBAHAYA):
        return "'" + teks
    return teks


def buat_csv(daftar):
    """Ubah daftar tugas jadi teks CSV (diawali BOM UTF-8 supaya Excel membacanya benar)."""
    buffer = io.StringIO()
    penulis = csv.writer(buffer, lineterminator="\r\n")
    penulis.writerow(HEADER)
    for tugas in daftar:
        penulis.writerow([
            tugas["id"],
            amankan_sel(tugas["judul"]),
            amankan_sel(tugas["kategori"]),
            amankan_sel(tugas["prioritas"]),
            amankan_sel(tugas["deadline"]),
            "Selesai" if tugas["selesai"] else "Belum",
        ])
    return "\ufeff" + buffer.getvalue()