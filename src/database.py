"""Penyimpanan tugas di SQLite (belum dipakai oleh tasks.py)."""

import sqlite3
from pathlib import Path

# Lokasi file database: <folder proyek>/data/tasks.db
FILE_DB = Path(__file__).resolve().parent.parent / "data" / "tasks.db"

# Hanya kolom ini yang boleh diubah lewat ubah()
KOLOM_UBAH = {"judul", "deadline", "kategori", "prioritas", "selesai"}


def buat_tabel(conn):
    """Buat tabel tugas kalau belum ada (aman dipanggil berulang)."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tugas (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            judul     TEXT    NOT NULL,
            kategori  TEXT    NOT NULL DEFAULT '',
            prioritas TEXT    NOT NULL DEFAULT 'sedang',
            deadline  TEXT    NOT NULL,
            selesai   INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()


def sambungkan(path=FILE_DB):
    """Buka koneksi ke database dan pastikan tabelnya ada.

    Pakai ":memory:" sebagai path untuk database sementara di memori.
    """
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    buat_tabel(conn)
    return conn


def _ke_dict(baris):
    """Ubah satu baris database jadi dictionary tugas."""
    tugas = dict(baris)
    tugas["selesai"] = bool(tugas["selesai"])
    return tugas


def tambah(conn, judul, deadline, kategori="", prioritas="sedang"):
    """Simpan tugas baru dan kembalikan tugas tersebut (lengkap dengan id).

    Validasi isi (format deadline, prioritas, dll.) tetap tugas tasks.py.
    """
    kursor = conn.execute(
        "INSERT INTO tugas (judul, kategori, prioritas, deadline) "
        "VALUES (?, ?, ?, ?)",
        (judul, kategori, prioritas, deadline),
    )
    conn.commit()
    return ambil_satu(conn, kursor.lastrowid)


def ambil_semua(conn):
    """Kembalikan semua tugas, diurutkan berdasarkan id."""
    baris = conn.execute("SELECT * FROM tugas ORDER BY id").fetchall()
    return [_ke_dict(b) for b in baris]


def ambil_satu(conn, id_tugas):
    """Kembalikan satu tugas, atau None kalau id tidak ditemukan."""
    baris = conn.execute(
        "SELECT * FROM tugas WHERE id = ?", (id_tugas,)
    ).fetchone()
    return _ke_dict(baris) if baris else None


def ubah(conn, id_tugas, **kolom):
    """Ubah kolom tugas. Kembalikan tugas setelah diubah, atau None kalau id tidak ada.

    Melempar ValueError kalau ada nama kolom yang tidak boleh diubah
    (misalnya "id"). Pengecekan ini juga mencegah nama kolom sembarang
    masuk ke perintah SQL.
    """
    asing = set(kolom) - KOLOM_UBAH
    if asing:
        raise ValueError(f"Kolom tidak boleh diubah: {', '.join(sorted(asing))}")

    if not kolom:
        return ambil_satu(conn, id_tugas)

    if "selesai" in kolom:
        kolom["selesai"] = int(bool(kolom["selesai"]))

    atur = ", ".join(f"{nama} = ?" for nama in kolom)
    kursor = conn.execute(
        f"UPDATE tugas SET {atur} WHERE id = ?",
        (*kolom.values(), id_tugas),
    )
    conn.commit()
    if kursor.rowcount == 0:
        return None
    return ambil_satu(conn, id_tugas)


def hapus(conn, id_tugas):
    """Hapus tugas. Kembalikan tugas yang dihapus, atau None kalau id tidak ada."""
    tugas = ambil_satu(conn, id_tugas)
    if tugas is None:
        return None
    conn.execute("DELETE FROM tugas WHERE id = ?", (id_tugas,))
    conn.commit()
    return tugas