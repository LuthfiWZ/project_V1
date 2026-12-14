import unittest
from pathlib import Path

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara

FILE_TEMPLATE = Path(__file__).resolve().parent.parent / "src" / "templates" / "index.html"


class TestHalamanUtama(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()

    def _halaman(self):
        respons = self.client.get("/")
        self.assertEqual(respons.status_code, 200)
        return respons.get_data(as_text=True)

    def test_template_ada_di_lokasi_yang_benar(self):
        self.assertTrue(FILE_TEMPLATE.exists())

    def test_halaman_berupa_html(self):
        respons = self.client.get("/")

        self.assertEqual(respons.status_code, 200)
        self.assertIn("text/html", respons.content_type)
        self.assertIn("<title>Task Manager Kuliah</title>", respons.get_data(as_text=True))

    def test_saat_kosong(self):
        halaman = self._halaman()

        self.assertIn("Belum ada tugas.", halaman)
        self.assertNotIn("<table", halaman)

    def test_menampilkan_tugas(self):
        tasks.tambah_tugas("Laporan Basis Data", "2026-12-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-12-21")
        tasks.tandai_selesai(1)

        halaman = self._halaman()

        self.assertIn("<table", halaman)
        self.assertIn("Laporan Basis Data", halaman)
        self.assertIn("Basis Data", halaman)
        self.assertIn("2026-12-20", halaman)
        self.assertIn("tinggi", halaman)
        self.assertIn("Kuis Algoritma", halaman)
        self.assertIn("Selesai", halaman)
        self.assertIn("Belum", halaman)
        self.assertNotIn("Belum ada tugas.", halaman)

    def test_kategori_kosong_tampil_strip(self):
        tasks.tambah_tugas("Kuis", "2026-12-21")

        self.assertIn("<td>-</td>", self._halaman())

    def test_judul_di_escape(self):
        tasks.tambah_tugas("<script>alert(1)</script>", "2026-12-20")

        halaman = self._halaman()

        self.assertNotIn("<script>alert(1)</script>", halaman)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", halaman)

    def test_perubahan_langsung_terlihat(self):
        tasks.tambah_tugas("Laporan", "2026-12-20")
        self.assertIn("Laporan", self._halaman())

        tasks.hapus_tugas(1)

        halaman = self._halaman()
        self.assertNotIn("Laporan", halaman)
        self.assertIn("Belum ada tugas.", halaman)

    def test_endpoint_json_tetap_jalan(self):
        tasks.tambah_tugas("Laporan", "2026-12-20")

        respons = self.client.get("/tugas")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.get_json()[0]["judul"], "Laporan")


if __name__ == "__main__":
    unittest.main()