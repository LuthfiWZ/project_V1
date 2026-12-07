def cari(conn, kata):
    """Kembalikan tugas yang judulnya mengandung kata, diurutkan berdasarkan id.

    Huruf besar/kecil diabaikan (hanya untuk huruf A-Z biasa, batasan bawaan SQLite).
    Kata kosong mengembalikan semua tugas.
    """
    kata = kata.strip()
    if not kata:
        return ambil_semua(conn)
    baris = conn.execute(
        "SELECT * FROM tugas WHERE instr(lower(judul), lower(?)) > 0 ORDER BY id",
        (kata,),
    ).fetchall()
    return [_ke_dict(b) for b in baris]


def saring(conn, kategori="", prioritas="", status=""):
    """Kembalikan tugas yang cocok dengan semua syarat yang diisi.

    kategori  : nama mata kuliah (huruf besar/kecil diabaikan), kosong = semua
    prioritas : "tinggi"/"sedang"/"rendah", kosong = semua
    status    : "selesai"/"belum"; kosong atau nilai lain = semua
    """
    syarat = []
    nilai = []

    kategori = kategori.strip()
    if kategori:
        syarat.append("lower(kategori) = lower(?)")
        nilai.append(kategori)
    if prioritas:
        syarat.append("prioritas = ?")
        nilai.append(prioritas)
    if status == "selesai":
        syarat.append("selesai = 1")
    elif status == "belum":
        syarat.append("selesai = 0")

    sql = "SELECT * FROM tugas"
    if syarat:
        sql += " WHERE " + " AND ".join(syarat)
    sql += " ORDER BY id"

    return [_ke_dict(b) for b in conn.execute(sql, nilai).fetchall()]