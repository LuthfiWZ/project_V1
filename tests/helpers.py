"""Fungsi bantu untuk test."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from src import database, tasks


def siapkan_data_sementara(test_case):
    """Siapkan penyimpanan bersih untuk satu test.

    - Database SQLite di memori dipasang ke tasks.
    - Salinan di memori dikosongkan.
    - FILE_DATA (JSON lama untuk migrasi) diarahkan ke folder sementara.

    Mengembalikan path file JSON sementara (belum ada isinya).
    """
    conn = database.sambungkan(":memory:")
    test_case.addCleanup(conn.close)
    tasks.gunakan_koneksi(conn)
    # Cleanup berjalan terbalik: koneksi dilepas dulu, baru ditutup
    test_case.addCleanup(tasks.gunakan_koneksi, None)
    tasks.daftar_tugas.clear()

    folder = tempfile.TemporaryDirectory()
    test_case.addCleanup(folder.cleanup)

    path = Path(folder.name) / "tasks.json"
    pengganti = patch.object(tasks, "FILE_DATA", path)
    pengganti.start()
    test_case.addCleanup(pengganti.stop)
    return path


def siapkan_database_sementara(test_case):
    """Buat database SQLite di memori untuk satu test, ditutup otomatis setelahnya."""
    conn = database.sambungkan(":memory:")
    test_case.addCleanup(conn.close)
    return conn


def isi_penyimpanan():
    """Baca isi database yang sedang dipakai tasks (untuk dicek di test)."""
    return database.ambil_semua(tasks.koneksi())