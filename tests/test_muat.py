import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from src import database, main, tasks
from tests.helpers import isi_penyimpanan, siapkan_data_sementara


class Dasar(unittest.TestCase):
    def setUp(self):
        self.path = siapkan_data_sementara(self)

    def _tulis(self, data):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f)


class TestMuatTugas(Dasar):
    def test_database_kosong(self):
        tasks.muat_tugas()

        self.assertEqual(tasks.daftar_tugas, [])

    def test_muat_dari_database(self):
        database.tambah(tasks.koneksi(), "Laporan", "2026-11-20", "Basis Data", "tinggi")

        tasks.muat_tugas()

        self.assertEqual(len(tasks.daftar_tugas), 1)
        self.assertEqual(tasks.daftar_tugas[0]["judul"], "Laporan")
        self.assertEqual(tasks.daftar_tugas[0]["prioritas"], "tinggi")

    def test_perubahan_bertahan_setelah_muat_ulang(self):
        tasks.tambah_tugas("Laporan", "2026-11-20")
        tasks.tandai_selesai(1)

        tasks.daftar_tugas.clear()  # seperti program ditutup lalu dibuka lagi
        tasks.muat_tugas()

        self.assertEqual(len(tasks.daftar_tugas), 1)
        self.assertTrue(tasks.daftar_tugas[0]["selesai"])

    def test_id_tidak_dipakai_ulang_setelah_muat(self):
        tasks.tambah_tugas("A", "2026-11-20")
        tasks.tambah_tugas("B", "2026-11-21")
        tasks.tambah_tugas("C", "2026-11-22")
        tasks.hapus_tugas(3)

        tasks.muat_tugas()
        baru = tasks.tambah_tugas("D", "2026-11-23")

        self.assertEqual(baru["id"], 4)

    def test_ubah_tersimpan_di_database(self):
        tasks.tambah_tugas("Laporan", "2026-11-20")

        tasks.ubah_tugas(1, judul="Baru", selesai=True)

        isi = isi_penyimpanan()
        self.assertEqual(isi[0]["judul"], "Baru")
        self.assertTrue(isi[0]["selesai"])


class TestMulai(Dasar):
    def test_mulai_memigrasi_json_lama(self):
        self._tulis([
            {"id": 1, "judul": "Laporan Basis Data", "kategori": "Basis Data",
             "prioritas": "tinggi", "deadline": "2026-11-20", "selesai": True},
            {"id": 3, "judul": "Kuis", "deadline": "2026-11-27"},
        ])

        tasks.mulai()

        self.assertEqual([t["id"] for t in tasks.daftar_tugas], [1, 3])
        self.assertTrue(tasks.daftar_tugas[0]["selesai"])
        self.assertEqual(tasks.daftar_tugas[1]["prioritas"], "sedang")
        self.assertEqual(tasks.tambah_tugas("C", "2026-11-28")["id"], 4)

    def test_mulai_tanpa_file_json(self):
        tasks.mulai()

        self.assertEqual(tasks.daftar_tugas, [])
        versi = tasks.koneksi().execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(versi, 1)

    def test_migrasi_hanya_sekali(self):
        self._tulis([
            {"id": 1, "judul": "A", "deadline": "2026-11-20"},
            {"id": 2, "judul": "B", "deadline": "2026-11-21"},
        ])
        tasks.mulai()
        tasks.hapus_tugas(2)

        tasks.mulai()  # program dibuka lagi: JSON lama tidak boleh dimigrasi ulang

        self.assertEqual([t["id"] for t in tasks.daftar_tugas], [1])

    def test_file_rusak_mulai_kosong(self):
        self.path.write_text("ini bukan json", encoding="utf-8")

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            tasks.mulai()

        self.assertEqual(tasks.daftar_tugas, [])
        self.assertIn("Peringatan", buffer.getvalue())

    def test_main_memuat_data_lama_saat_dibuka(self):
        self._tulis([
            {"id": 1, "judul": "Laporan Basis Data",
             "deadline": "2026-11-20", "selesai": False},
        ])

        buffer = io.StringIO()
        with patch("builtins.input", side_effect=["2", "0"]):
            with redirect_stdout(buffer):
                main.main()

        self.assertIn("Laporan Basis Data", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()