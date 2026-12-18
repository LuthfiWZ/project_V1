import unittest
from pathlib import Path

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara

FILE_CSS = Path(__file__).resolve().parent.parent / "src" / "static" / "style.css"


class TestGaya(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()

    def _halaman(self):
        return self.client.get("/").get_data(as_text=True)

    def test_file_css_ada_di_lokasi_yang_benar(self):
        self.assertTrue(FILE_CSS.exists())

    def test_halaman_menaut_css(self):
        self.assertIn('href="/static/style.css"', self._halaman())

    def test_css_bisa_diakses(self):
        respons = self.client.get("/static/style.css")
        self.addCleanup(respons.close)

        self.assertEqual(respons.status_code, 200)
        self.assertIn("text/css", respons.content_type)

    def test_css_punya_aturan_untuk_baris_selesai(self):
        isi = FILE_CSS.read_text(encoding="utf-8")

        self.assertIn("tr.selesai", isi)

    def test_baris_selesai_diberi_kelas(self):
        tasks.tambah_tugas("Laporan", "2026-12-20")
        tasks.tambah_tugas("Kuis", "2026-12-21")
        tasks.tandai_selesai(1)

        halaman = self._halaman()

        self.assertEqual(halaman.count('<tr class="selesai">'), 1)

    def test_tanpa_tugas_selesai_tidak_ada_kelas_selesai(self):
        tasks.tambah_tugas("Laporan", "2026-12-20")

        self.assertNotIn('class="selesai"', self._halaman())

    def test_tombol_hapus_dan_pesan_punya_kelas(self):
        tasks.tambah_tugas("Laporan", "2026-12-20")

        halaman = self.client.post(
            "/hapus/1", follow_redirects=True
        ).get_data(as_text=True)

        self.assertIn('class="pesan sukses"', halaman)

        tasks.tambah_tugas("Kuis", "2026-12-21")
        self.assertIn('class="bahaya"', self._halaman())

    def test_pesan_galat_punya_kelas(self):
        halaman = self.client.post(
            "/tambah", data={"judul": "", "deadline": "2026-12-20"}
        ).get_data(as_text=True)

        self.assertIn('class="pesan galat"', halaman)

    def test_file_statis_tidak_bisa_baca_di_luar_folder(self):
        respons = self.client.get("/static/../api.py")
        self.addCleanup(respons.close)

        self.assertEqual(respons.status_code, 404)


if __name__ == "__main__":
    unittest.main()