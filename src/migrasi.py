"""Pindahkan data tugas dari file JSON ke database SQLite."""

from src import database, logger, storage
from src.validasi import PRIORITAS_VALID, deadline_valid


def _rapikan(tugas):
    """Kembalikan tugas yang sudah dilengkapi nilai default, atau None kalau tidak valid."""
    id_tugas = tugas.get("id")
    if not isinstance(id_tugas, int) or isinstance(id_tugas, bool) or id_tugas < 1:
        return None

    judul = tugas.get("judul")
    if not isinstance(judul, str) or not judul.strip():
        return None

    deadline = tugas.get("deadline")
    if not isinstance(deadline, str) or not deadline_valid(deadline):
        return None

    kategori = tugas.get("kategori", "")
    prioritas = tugas.get("prioritas", "sedang")
    selesai = tugas.get("selesai", False)
    if not isinstance(kategori, str):
        return None
    if prioritas not in PRIORITAS_VALID:
        return None
    if not isinstance(selesai, bool):
        return None

    return {
        "id": id_tugas,
        "judul": judul.strip(),
        "kategori": kategori.strip(),
        "prioritas": prioritas,
        "deadline": deadline,
        "selesai": selesai,
    }


def migrasi_json_ke_db(path_json, conn):
    """Salin semua tugas dari file JSON ke database.

    - id lama dipertahankan, jadi alamat /tugas/<id> di API tidak berubah.
    - Data yang tidak valid atau id-nya sudah ada di database dilewati.
    - Aman dijalankan berulang kali (tidak membuat data ganda).
    - File JSON tidak diubah atau dihapus.

    Mengembalikan (jumlah_berhasil, jumlah_dilewati).
    """
    berhasil = 0
    dilewati = 0

    for mentah in storage.baca_json(path_json):
        tugas = _rapikan(mentah)
        if tugas is None:
            dilewati += 1
            logger.peringatan(f"Migrasi: data dilewati (tidak valid): id={mentah.get('id')}")
            continue
        if database.sisipkan(conn, tugas):
            berhasil += 1
        else:
            dilewati += 1
            logger.peringatan(f"Migrasi: id={tugas['id']} sudah ada, dilewati")

    logger.info(f"Migrasi selesai: {berhasil} berhasil, {dilewati} dilewati")
    return berhasil, dilewati