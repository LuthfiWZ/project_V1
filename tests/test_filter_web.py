import unittest
from datetime import date

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestFilterWeb(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(sekarang=lambda: date(2026, 12, 22)).test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2026-12-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-12-30", "Algoritma", "sedang")
        tasks.tambah_tugas("Presentasi Jaringan", "2027-01-10", "Jaringan", "rendah")
        tasks.tandai_selesai(1)

    def _halaman(self, url="/"):
        respons = self.client.get(url)
        self.assertEqual(respons.status_code, 200)
        return respons.get_data(as_text=True)

    def test_halaman_punya_form_filter(self):
        halaman = self._halaman()

        self.assertIn('<form method="get" action="/" class="form-filter">', halaman)
        self.assertIn('name="q"', halaman)
        self.assertIn('name="status"', halaman)

    def test_tanpa_filter_semua_tampil(self):
        halaman = self._halaman()

        for judul in ["Laporan Basis Data", "Kuis Algoritma", "Presentasi Jaringan"]:
            with self.subTest(judul=judul):
                self.assertIn(judul, halaman)

    def test_cari_dengan_q(self):
        halaman = self._halaman("/?q=KUIS")

        self.assertIn("Kuis Algoritma", halaman)
        self.assertNotIn("Laporan Basis Data", halaman)
        self.assertNotIn("Presentasi Jaringan", halaman)

    def test_filter_kategori(self):
        halaman = self._halaman("/?kategori=basis data")

        self.assertIn("Laporan Basis Data", halaman)
        self.assertNotIn("Kuis Algoritma", halaman)

    def test_filter_prioritas(self):
        halaman = self._halaman("/?prioritas=rendah")

        self.assertIn("Presentasi Jaringan", halaman)
        self.assertNotIn("Kuis Algoritma", halaman)

    def test_filter_status(self):
        selesai = self._halaman("/?status=selesai")
        belum = self._halaman("/?status=belum")

        self.assertIn("Laporan Basis Data", selesai)
        self.assertNotIn("Kuis Algoritma", selesai)
        self.assertNotIn("Laporan Basis Data", belum)
        self.assertIn("Kuis Algoritma", belum)

    def test_filter_gabungan(self):
        halaman = self._halaman("/?q=jaringan&status=belum&prioritas=rendah")

        self.assertIn("Presentasi Jaringan", halaman)
        self.assertNotIn("Kuis Algoritma", halaman)

    def test_tidak_ada_hasil(self):
        halaman = self._halaman("/?q=kuis&status=selesai")

        self.assertIn("Tidak ada tugas yang cocok.", halaman)
        self.assertNotIn("<table", halaman)
        self.assertNotIn("Belum ada tugas.", halaman)

    def test_tanpa_tugas_dan_tanpa_filter_tetap_pesan_lama(self):
        for id_tugas in [1, 2, 3]:
            tasks.hapus_tugas(id_tugas)

        self.assertIn("Belum ada tugas.", self._halaman())

    def test_prioritas_salah_diabaikan_dengan_pesan(self):
        halaman = self._halaman("/?prioritas=penting")

        self.assertIn("Prioritas harus", halaman)
        self.assertIn("Kuis Algoritma", halaman)
        self.assertIn("Laporan Basis Data", halaman)

    def test_status_salah_diabaikan_dengan_pesan(self):
        halaman = self._halaman("/?status=setengah")

        self.assertIn("Status harus", halaman)
        self.assertIn("Kuis Algoritma", halaman)

    def test_nilai_filter_dipertahankan_di_form(self):
        halaman = self._halaman("/?q=kuis&kategori=Algoritma&prioritas=rendah&status=belum")

        self.assertIn('value="kuis"', halaman)
        self.assertIn('value="Algoritma"', halaman)
        self.assertEqual(halaman.count('<option value="rendah" selected>'), 1)
        self.assertIn('<option value="belum" selected>', halaman)

    def test_q_di_escape(self):
        halaman = self._halaman("/?q=<script>alert(1)</script>")

        self.assertNotIn("<script>alert(1)</script>", halaman)
        self.assertIn("&lt;script&gt;", halaman)

    def test_persen_dicari_apa_adanya(self):
        tasks.tambah_tugas("Diskon 100%", "2027-02-01")

        halaman = self._halaman("/?q=%25")

        self.assertIn("Diskon 100%", halaman)
        self.assertNotIn("Kuis Algoritma", halaman)

    def test_penanda_deadline_tetap_muncul_pada_hasil_filter(self):
        tasks.tambah_tugas("Laporan Susulan", "2026-12-20")

        halaman = self._halaman("/?q=susulan")

        self.assertIn('<span class="lencana terlambat">Terlambat</span>', halaman)

    def test_tombol_aksi_tetap_ada_pada_hasil_filter(self):
        halaman = self._halaman("/?q=kuis")

        self.assertIn('action="/hapus/2"', halaman)
        self.assertIn('action="/selesai/2"', halaman)

    def test_endpoint_json_tetap_jalan(self):
        respons = self.client.get("/tugas?q=kuis")

        self.assertEqual([t["id"] for t in respons.get_json()], [2])


if __name__ == "__main__":
    unittest.main()