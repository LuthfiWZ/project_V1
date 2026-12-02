def sisipkan(conn, tugas):
    """Simpan tugas dengan id yang sudah ditentukan (dipakai saat migrasi).

    Kembalikan True kalau tersimpan, False kalau id sudah ada
    (data lama tidak ditimpa).
    """
    kursor = conn.execute(
        "INSERT OR IGNORE INTO tugas "
        "(id, judul, kategori, prioritas, deadline, selesai) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            tugas["id"],
            tugas["judul"],
            tugas["kategori"],
            tugas["prioritas"],
            tugas["deadline"],
            int(tugas["selesai"]),
        ),
    )
    conn.commit()
    return kursor.rowcount == 1