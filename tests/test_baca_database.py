import io
import unittest
from contextlib import redirect_stdout

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestBacaDariDatabase(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2026-11-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-11-27")
        tasks.tandai_selesai(1)
        tasks.daftar_tugas.clear()  # salinan memori sengaja dikosongkan

    def _cetak(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            tasks.tampilkan_tugas()
        return buffer.getvalue()

    def test_semua_tugas_dari_database(self):
        hasil = tasks.semua_tugas()

        self.assertEqual([t["id"] for t in hasil], [1, 2])
        self.assertIs(hasil[0]["selesai"], True)

    def test_ambil_tugas(self):
        self.assertEqual(tasks.ambil_tugas(2)["judul"], "Kuis Algoritma")

    def test_ambil_tugas_tidak_ada(self):
        self.assertIsNone(tasks.ambil_tugas(99))

    def test_tampilkan_tugas_dari_database(self):
        output = self._cetak()

        self.assertIn("Laporan Basis Data", output)
        self.assertIn("Kuis Algoritma", output)
        self.assertIn("Selesai", output)

    def test_tampilkan_dengan_daftar_sendiri_tetap_jalan(self):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            tasks.tampilkan_tugas(tasks.cari_tugas("kuis"))

        self.assertIn("Kuis Algoritma", buffer.getvalue())
        self.assertNotIn("Laporan", buffer.getvalue())

    def test_api_satu_tugas_dari_database(self):
        respons = self.client.get("/tugas/1")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.get_json()["judul"], "Laporan Basis Data")
        self.assertTrue(respons.get_json()["selesai"])

    def test_api_satu_tugas_tidak_ada(self):
        self.assertEqual(self.client.get("/tugas/99").status_code, 404)

    def test_api_daftar_dari_database(self):
        respons = self.client.get("/tugas")

        self.assertEqual([t["id"] for t in respons.get_json()], [1, 2])


class TestTampilkanKosong(unittest.TestCase):
    def test_database_kosong(self):
        siapkan_data_sementara(self)

        buffer = io.StringIO()
        with redirect_stdout(buffer):
            tasks.tampilkan_tugas()

        self.assertIn("Belum ada tugas.", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()