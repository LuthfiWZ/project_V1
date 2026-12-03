"""Logika inti pengelolaan tugas.

Data disimpan di SQLite. daftar_tugas adalah salinan di memori yang
selalu diperbarui bersamaan dengan database.
"""

from pathlib import Path

from src import database, logger, migrasi, tampilan
from src.validasi import PRIORITAS_VALID, STATUS_VALID, deadline_valid

# File JSON lama, hanya dibaca satu kali saat migrasi: <folder proyek>/data/tasks.json
FILE_DATA = Path(__file__).resolve().parent.parent / "data" / "tasks.json"

daftar_tugas = []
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
    3. Muat semua tugas ke memori.
    """
    conn = koneksi()
    if conn.execute("PRAGMA user_version").fetchone()[0] == 0:
        migrasi.migrasi_json_ke_db(FILE_DATA, conn)
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
    muat_tugas()


def muat_tugas():
    """Muat ulang semua tugas dari database ke memori."""
    daftar_tugas.clear()
    daftar_tugas.extend(database.ambil_semua(koneksi()))
    logger.info(f"Data dimuat: {len(daftar_tugas)} tugas")


def _cari(id_tugas):
    """Kembalikan tugas di memori dengan id tertentu, atau None."""
    for tugas in daftar_tugas:
        if tugas["id"] == id_tugas:
            return tugas
    return None


def _perbarui(id_tugas, **kolom):
    """Ubah kolom di database lalu samakan salinan di memori.

    Mengembalikan tugas yang diubah, atau None kalau id tidak ada.
    """
    target = _cari(id_tugas)
    if target is None:
        return None
    baru = database.ubah(koneksi(), id_tugas, **kolom)
    if baru is None:  # database dan memori tidak sinkron
        daftar_tugas.remove(target)
        return None
    target.update(baru)
    return target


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
    daftar_tugas.append(tugas)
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
    if _cari(id_tugas) is None:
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

    target = _perbarui(id_tugas, **kolom)
    if target is not None:
        logger.info(f"Tugas diubah: id={id_tugas}")
    return target


def cari_tugas(kata):
    """Kembalikan tugas yang judulnya mengandung kata (tanpa peduli huruf besar/kecil)."""
    kata = kata.strip().lower()
    return [t for t in daftar_tugas if kata in t["judul"].lower()]


def filter_tugas(kategori="", prioritas="", status=""):
    """Kembalikan tugas yang cocok dengan semua syarat yang diisi.

    kategori  : nama mata kuliah (tanpa peduli huruf besar/kecil), kosong = semua
    prioritas : "tinggi"/"sedang"/"rendah", kosong = semua
    status    : "selesai"/"belum", kosong = semua
    """
    hasil = []
    for tugas in daftar_tugas:
        if kategori and tugas.get("kategori", "").lower() != kategori.strip().lower():
            continue
        if prioritas and tugas.get("prioritas", "sedang") != prioritas:
            continue
        if status == "selesai" and not tugas["selesai"]:
            continue
        if status == "belum" and tugas["selesai"]:
            continue
        hasil.append(tugas)
    return hasil


def tampilkan_tugas(daftar=None):
    """Cetak tugas sebagai tabel. Tanpa argumen: cetak semua tugas."""
    tampilan.cetak_tabel(daftar_tugas if daftar is None else daftar)


def tandai_selesai(id_tugas):
    """Tandai tugas dengan id tertentu sebagai selesai.

    Mengembalikan tugas yang diubah, atau None kalau id tidak ditemukan.
    """
    target = _perbarui(id_tugas, selesai=True)
    if target is None:
        logger.peringatan(f"Tandai selesai gagal: id={id_tugas} tidak ditemukan")
        return None
    logger.info(f"Tugas ditandai selesai: id={id_tugas}")
    return target


def hapus_tugas(id_tugas):
    """Hapus tugas dengan id tertentu.

    Mengembalikan tugas yang dihapus, atau None kalau id tidak ditemukan.
    """
    target = _cari(id_tugas)
    if target is None:
        logger.peringatan(f"Hapus gagal: id={id_tugas} tidak ditemukan")
        return None
    database.hapus(koneksi(), id_tugas)
    daftar_tugas.remove(target)
    logger.info(f"Tugas dihapus: id={id_tugas}")
    return target