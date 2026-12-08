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