import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import database, konfigurasi, tasks


class TestAmbilPort(unittest.TestCase):
    def test_bawaan_kalau_tidak_ada(self):
        self.assertEqual(konfigurasi.ambil_port({}), 5000)

    def test_bawaan_kalau_kosong(self):
        for nilai in ["", "   "]:
            with self.subTest(nilai=nilai):
                self.assertEqual(konfigurasi.ambil_port({"TASKS_PORT": nilai}), 5000)

    def test_port_valid(self):
        self.assertEqual(konfigurasi.ambil_port({"TASKS_PORT": "8080"}), 8080)
        self.assertEqual(konfigurasi.ambil_port({"TASKS_PORT": " 1 "}), 1)
        self.assertEqual(konfigurasi.ambil_port({"TASKS_PORT": "65535"}), 65535)

    def test_port_tidak_valid(self):
        for nilai in ["abc", "0", "65536", "-1", "80.5", "50 00", "²"]:
            with self.subTest(nilai=nilai):
                with self.assertRaises(ValueError):
                    konfigurasi.ambil_port({"TASKS_PORT": nilai})

    def test_membaca_environment_asli_kalau_tanpa_argumen(self):
        with patch.dict(os.environ, {"TASKS_PORT": "7000"}):
            self.assertEqual(konfigurasi.ambil_port(), 7000)


class TestAmbilPathDb(unittest.TestCase):
    def test_bawaan(self):
        self.assertEqual(konfigurasi.ambil_path_db({}), database.FILE_DB)
        self.assertEqual(konfigurasi.ambil_path_db({"TASKS_DB": "  "}), database.FILE_DB)

    def test_dari_environment(self):
        hasil = konfigurasi.ambil_path_db({"TASKS_DB": " data/lain.db "})

        self.assertEqual(hasil, Path("data/lain.db"))


class TestKoneksiMemakaiKonfigurasi(unittest.TestCase):
    def test_tasks_memakai_tasks_db(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)  # dijalankan paling akhir
        path = Path(folder.name) / "sub" / "uji.db"

        with patch.dict(os.environ, {"TASKS_DB": str(path)}):
            tasks.gunakan_koneksi(None)
            conn = tasks.koneksi()
        self.addCleanup(conn.close)
        self.addCleanup(tasks.gunakan_koneksi, None)

        tasks.tambah_tugas("Laporan", "2026-12-30")

        self.assertTrue(path.exists())
        self.assertEqual(database.ambil_semua(conn)[0]["judul"], "Laporan")


class TestDokumenKonfigurasi(unittest.TestCase):
    def test_dokumen_menjelaskan_variabel(self):
        isi = (Path(__file__).resolve().parent.parent / "docs" / "konfigurasi.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("TASKS_PORT", isi)
        self.assertIn("TASKS_DB", isi)


if __name__ == "__main__":
    unittest.main()