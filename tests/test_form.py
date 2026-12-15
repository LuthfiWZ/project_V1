import unittest

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestFormTambah(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()

    def _kirim(self, **data):
        return self.client.post("/tambah", data=data)

    def test_halaman_punya_form(self):
        halaman = self.client.get("/").get_data(as_text=True)

        self.assertIn('<form method="post" action="/tambah">', halaman)
        for nama in ["judul", "deadline", "kategori", "prioritas"]:
            with self.subTest(nama=nama):
                self.assertIn(f'name="{nama}"', halaman)

    def test_tambah_berhasil_mengarahkan_ke_beranda(self):
        respons = self._kirim(judul="Laporan", deadline="2026-12-20")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("pesan=ditambah", respons.headers["Location"])
        self.assertEqual(len(tasks.semua_tugas()), 1)

    def test_tambah_berhasil_menyimpan_semua_field(self):
        self._kirim(
            judul="  Laporan  ", deadline="2026-12-20",
            kategori=" Basis Data ", prioritas="TINGGI",
        )

        tugas = tasks.ambil_tugas(1)
        self.assertEqual(tugas["judul"], "Laporan")
        self.assertEqual(tugas["kategori"], "Basis Data")
        self.assertEqual(tugas["prioritas"], "tinggi")

    def test_prioritas_kosong_jadi_sedang(self):
        self._kirim(judul="Laporan", deadline="2026-12-20")

        self.assertEqual(tasks.ambil_tugas(1)["prioritas"], "sedang")

    def test_setelah_redirect_tampil_pesan_dan_tugas(self):
        respons = self.client.post(
            "/tambah",
            data={"judul": "Laporan Akhir", "deadline": "2026-12-20"},
            follow_redirects=True,
        )

        halaman = respons.get_data(as_text=True)
        self.assertEqual(respons.status_code, 200)
        self.assertIn("Tugas berhasil ditambahkan.", halaman)
        self.assertIn("Laporan Akhir", halaman)

    def test_judul_kosong_ditolak(self):
        for judul in ["", "   "]:
            with self.subTest(judul=judul):
                respons = self._kirim(judul=judul, deadline="2026-12-20")

                self.assertEqual(respons.status_code, 400)
                self.assertIn("Judul tidak boleh kosong.", respons.get_data(as_text=True))

        self.assertEqual(tasks.semua_tugas(), [])

    def test_deadline_salah_ditolak(self):
        for deadline in ["besok", "20-12-2026", "2026-02-30", ""]:
            with self.subTest(deadline=deadline):
                respons = self._kirim(judul="Laporan", deadline=deadline)

                self.assertEqual(respons.status_code, 400)
                self.assertIn("Deadline harus berformat", respons.get_data(as_text=True))

        self.assertEqual(tasks.semua_tugas(), [])

    def test_prioritas_salah_ditolak(self):
        respons = self._kirim(judul="Laporan", deadline="2026-12-20", prioritas="penting")

        self.assertEqual(respons.status_code, 400)
        self.assertIn("Prioritas harus", respons.get_data(as_text=True))
        self.assertEqual(tasks.semua_tugas(), [])

    def test_isian_dipertahankan_saat_galat(self):
        respons = self._kirim(
            judul="Laporan Akhir", deadline="besok",
            kategori="Jaringan", prioritas="rendah",
        )

        halaman = respons.get_data(as_text=True)
        self.assertIn('value="Laporan Akhir"', halaman)
        self.assertIn('value="Jaringan"', halaman)
        self.assertIn('<option value="rendah" selected>', halaman)

    def test_isian_di_escape_saat_galat(self):
        respons = self._kirim(judul='"><script>alert(1)</script>', deadline="besok")

        halaman = respons.get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", halaman)
        self.assertIn("&lt;script&gt;", halaman)

    def test_field_hilang_tidak_membuat_error_server(self):
        respons = self.client.post("/tambah", data={})

        self.assertEqual(respons.status_code, 400)
        self.assertEqual(tasks.semua_tugas(), [])

    def test_pesan_sukses_hanya_dari_kode_yang_dikenal(self):
        halaman = self.client.get("/?pesan=<b>palsu</b>").get_data(as_text=True)

        self.assertNotIn("palsu", halaman)
        self.assertNotIn("Tugas berhasil ditambahkan.", halaman)

    def test_endpoint_json_tetap_jalan(self):
        respons = self.client.post(
            "/tugas", json={"judul": "Laporan", "deadline": "2026-12-20"}
        )

        self.assertEqual(respons.status_code, 201)


if __name__ == "__main__":
    unittest.main()