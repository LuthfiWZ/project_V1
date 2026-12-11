"""Logika inti pengelolaan tugas.

Data disimpan di SQLite dan semua operasi langsung membaca atau menulis
ke database. Tidak ada salinan di memori.
"""

from pathlib import Path

from src import database, logger, migrasi, tampilan
from src.validasi import PRIORITAS_VALID, STATUS_VALID, deadline_valid

# File JSON lama, hanya dibaca satu kali saat migrasi: <folder proyek>/data/tasks.json
FILE_DATA = Path(__file__).resolve().parent.parent / "data" / "tasks.json"

_conn = None


def gunakan_koneksi(conn):
    """Pakai koneksi database tertentu (dipakai test). None = reset."""
    global _conn
    _conn = conn


def koneksi():
    """Kembalikan koneksi database; buka database asli kalau belum ada."""
    global _conn
    if _conn is None:
        _conn = database.sambungkan()
    return _conn


def mulai():
    """Dipanggil sekali saat program dibuka.

    1. Sambung ke database.
    2. Kalau belum pernah, pindahkan data dari file JSON lama (hanya sekali,
       supaya tugas yang sudah dihapus tidak muncul lagi dari JSON).
    3. Catat jumlah tugas ke log.
    """
    conn = koneksi()
    if conn.execute("PRAGMA user_version").fetchone()[0] == 0:
        migrasi.migrasi_json_ke_db(FILE_DATA, conn)
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
    muat_tugas()


def muat_tugas():
    """Catat jumlah tugas yang ada di database ke log.

    Tidak ada lagi salinan di memori yang perlu dimuat; fungsi ini
    dipertahankan supaya pemanggil lama tetap jalan.
    """
    logger.info(f"Data dimuat: {len(semua_tugas())} tugas")


def semua_tugas():
    """Kembalikan semua tugas langsung dari database, diurutkan berdasarkan id."""
    return database.ambil_semua(koneksi())


def ambil_tugas(id_tugas):
    """Kembalikan satu tugas dari database, atau None kalau id tidak ditemukan."""
    return database.ambil_satu(koneksi(), id_tugas)


def tambah_tugas(judul, deadline, kategori="", prioritas="sedang"):
    """Tambah tugas baru dan kembalikan tugas tersebut.

    judul     : nama tugas, contoh "Laporan Basis Data"
    deadline  : string tanggal format YYYY-MM-DD, contoh "2026-11-20"
    kategori  : mata kuliah (opsional), contoh "Basis Data"
    prioritas : "tinggi", "sedang" (default), atau "rendah"

    Melempar ValueError kalau judul kosong, atau deadline/prioritas tidak valid.
    """
    judul = judul.strip()
    if not judul:
        raise ValueError("Judul tidak boleh kosong.")
    if not deadline_valid(deadline):
        raise ValueError("Deadline harus berformat YYYY-MM-DD dan tanggalnya valid.")
    if prioritas not in PRIORITAS_VALID:
        raise ValueError("Prioritas harus tinggi, sedang, atau rendah.")

    tugas = database.tambah(koneksi(), judul, deadline, kategori, prioritas)
    logger.info(f"Tugas ditambahkan: id={tugas['id']}, judul={judul}")
    return tugas


def ubah_tugas(
    id_tugas,
    judul=None,
    deadline=None,
    kategori=None,
    prioritas=None,
    selesai=None,
):
    """Ubah field tugas. Field yang bernilai None tidak diubah.

    Mengembalikan tugas yang diubah, atau None kalau id tidak ditemukan.
    Melempar ValueError kalau ada nilai yang tidak valid. Semua nilai
    divalidasi dulu, jadi kalau ada yang salah, tidak ada yang berubah.
    """
    if ambil_tugas(id_tugas) is None:
        logger.peringatan(f"Ubah gagal: id={id_tugas} tidak ditemukan")
        return None

    if judul is not None:
        judul = judul.strip()
        if not judul:
            raise ValueError("Judul tidak boleh kosong.")
    if deadline is not None and not deadline_valid(deadline):
        raise ValueError("Deadline harus berformat YYYY-MM-DD dan tanggalnya valid.")
    if prioritas is not None and prioritas not in PRIORITAS_VALID:
        raise ValueError("Prioritas harus tinggi, sedang, atau rendah.")
    if selesai is not None and not isinstance(selesai, bool):
        raise ValueError("Selesai harus true atau false.")

    kolom = {}
    if judul is not None:
        kolom["judul"] = judul
    if deadline is not None:
        kolom["deadline"] = deadline
    if kategori is not None:
        kolom["kategori"] = kategori.strip()
    if prioritas is not None:
        kolom["prioritas"] = prioritas
    if selesai is not None:
        kolom["selesai"] = selesai

    tugas = database.ubah(koneksi(), id_tugas, **kolom)
    if tugas is not None:
        logger.info(f"Tugas diubah: id={id_tugas}")
    return tugas


def cari_tugas(kata):
    """Kembalikan tugas yang judulnya mengandung kata (huruf A-Z besar/kecil diabaikan).

    Dikerjakan oleh database lewat SQL.
    """
    return database.cari(koneksi(), kata)


def filter_tugas(kategori="", prioritas="", status=""):
    """Kembalikan tugas yang cocok dengan semua syarat yang diisi.

    kategori  : nama mata kuliah (huruf A-Z besar/kecil diabaikan), kosong = semua
    prioritas : "tinggi"/"sedang"/"rendah", kosong = semua
    status    : "selesai"/"belum", kosong = semua

    Dikerjakan oleh database lewat SQL.
    """
    return database.saring(koneksi(), kategori, prioritas, status)


def tampilkan_tugas(daftar=None):
    """Cetak tugas sebagai tabel. Tanpa argumen: cetak semua tugas dari database."""
    tampilan.cetak_tabel(semua_tugas() if daftar is None else daftar)


def tandai_selesai(id_tugas):
    """Tandai tugas dengan id tertentu sebagai selesai.

    Mengembalikan tugas yang diubah, atau None kalau id tidak ditemukan.
    """
    tugas = database.ubah(koneksi(), id_tugas, selesai=True)
    if tugas is None:
        logger.peringatan(f"Tandai selesai gagal: id={id_tugas} tidak ditemukan")
        return None
    logger.info(f"Tugas ditandai selesai: id={id_tugas}")
    return tugas


def hapus_tugas(id_tugas):
    """Hapus tugas dengan id tertentu.

    Mengembalikan tugas yang dihapus, atau None kalau id tidak ditemukan.
    """
    tugas = database.hapus(koneksi(), id_tugas)
    if tugas is None:
        logger.peringatan(f"Hapus gagal: id={id_tugas} tidak ditemukan")
        return None
    logger.info(f"Tugas dihapus: id={id_tugas}")
    return tugas