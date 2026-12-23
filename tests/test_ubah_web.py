import unittest

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestUbahWeb(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2026-12-30", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-12-31")

    def _ubah(self, id_tugas=1, **data):
        return self.client.post(f"/ubah/{id_tugas}", data=data)

    def test_tabel_punya_tautan_ubah(self):
        halaman = self.client.get("/").get_data(as_text=True)

        self.assertIn('href="/ubah/1"', halaman)
        self.assertIn('href="/ubah/2"', halaman)

    def test_form_terisi_data_tugas(self):
        respons = self.client.get("/ubah/1")

        halaman = respons.get_data(as_text=True)
        self.assertEqual(respons.status_code, 200)
        self.assertIn('action="/ubah/1"', halaman)
        self.assertIn('value="Laporan Basis Data"', halaman)
        self.assertIn('value="2026-12-30"', halaman)
        self.assertIn('value="Basis Data"', halaman)
        self.assertIn('<option value="tinggi" selected>', halaman)

    def test_form_id_tidak_ada_mengarahkan_ke_beranda(self):
        respons = self.client.get("/ubah/99")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("pesan=tidak_ditemukan", respons.headers["Location"])

    def test_id_bukan_angka(self):
        self.assertEqual(self.client.get("/ubah/abc").status_code, 404)
        self.assertEqual(self.client.post("/ubah/abc").status_code, 404)

    def test_ubah_berhasil(self):
        respons = self._ubah(
            judul="  Laporan Akhir  ", deadline="2027-01-05",
            kategori=" Jaringan ", prioritas="RENDAH",
        )

        self.assertEqual(respons.status_code, 303)
        self.assertIn("pesan=diubah", respons.headers["Location"])
        tugas = tasks.ambil_tugas(1)
        self.assertEqual(tugas["judul"], "Laporan Akhir")
        self.assertEqual(tugas["deadline"], "2027-01-05")
        self.assertEqual(tugas["kategori"], "Jaringan")
        self.assertEqual(tugas["prioritas"], "rendah")

    def test_ubah_tidak_menyentuh_tugas_lain(self):
        self._ubah(judul="Baru", deadline="2027-01-05")

        self.assertEqual(tasks.ambil_tugas(2)["judul"], "Kuis Algoritma")

    def test_status_selesai_dipertahankan(self):
        tasks.tandai_selesai(1)

        self._ubah(judul="Baru", deadline="2027-01-05")

        self.assertIs(tasks.ambil_tugas(1)["selesai"], True)

    def test_kategori_boleh_dikosongkan(self):
        self._ubah(judul="Laporan", deadline="2026-12-30", kategori="")

        self.assertEqual(tasks.ambil_tugas(1)["kategori"], "")

    def test_prioritas_kosong_jadi_sedang(self):
        self._ubah(judul="Laporan", deadline="2026-12-30")

        self.assertEqual(tasks.ambil_tugas(1)["prioritas"], "sedang")

    def test_pesan_sukses_setelah_redirect(self):
        respons = self.client.post(
            "/ubah/1",
            data={"judul": "Laporan Akhir", "deadline": "2027-01-05"},
            follow_redirects=True,
        )

        halaman = respons.get_data(as_text=True)
        self.assertEqual(respons.status_code, 200)
        self.assertIn("Tugas berhasil diubah.", halaman)
        self.assertIn("Laporan Akhir", halaman)

    def test_judul_kosong_ditolak(self):
        for judul in ["", "   "]:
            with self.subTest(judul=judul):
                respons = self._ubah(judul=judul, deadline="2027-01-05")

                self.assertEqual(respons.status_code, 400)
                self.assertIn("Judul tidak boleh kosong.", respons.get_data(as_text=True))

        self.assertEqual(tasks.ambil_tugas(1)["judul"], "Laporan Basis Data")

    def test_deadline_salah_ditolak(self):
        for deadline in ["besok", "2026-02-30", ""]:
            with self.subTest(deadline=deadline):
                respons = self._ubah(judul="Baru", deadline=deadline)

                self.assertEqual(respons.status_code, 400)
                self.assertIn("Deadline harus berformat", respons.get_data(as_text=True))

        self.assertEqual(tasks.ambil_tugas(1)["judul"], "Laporan Basis Data")

    def test_prioritas_salah_ditolak(self):
        respons = self._ubah(judul="Baru", deadline="2027-01-05", prioritas="penting")

        self.assertEqual(respons.status_code, 400)
        self.assertIn("Prioritas harus", respons.get_data(as_text=True))
        self.assertEqual(tasks.ambil_tugas(1)["prioritas"], "tinggi")

    def test_isian_dipertahankan_saat_galat(self):
        respons = self._ubah(
            judul="Judul Baru", deadline="besok",
            kategori="Jaringan", prioritas="rendah",
        )

        halaman = respons.get_data(as_text=True)
        self.assertIn('action="/ubah/1"', halaman)
        self.assertIn('value="Judul Baru"', halaman)
        self.assertIn('value="Jaringan"', halaman)
        self.assertIn('<option value="rendah" selected>', halaman)

    def test_isian_di_escape(self):
        respons = self._ubah(judul='"><script>alert(1)</script>', deadline="besok")

        halaman = respons.get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", halaman)
        self.assertIn("&lt;script&gt;", halaman)

    def test_ubah_id_tidak_ada(self):
        respons = self._ubah(id_tugas=99, judul="X", deadline="2027-01-05")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("pesan=tidak_ditemukan", respons.headers["Location"])
        self.assertEqual(len(tasks.semua_tugas()), 2)

    def test_field_hilang_tidak_membuat_error_server(self):
        respons = self.client.post("/ubah/1", data={})

        self.assertEqual(respons.status_code, 400)
        self.assertEqual(tasks.ambil_tugas(1)["judul"], "Laporan Basis Data")

    def test_endpoint_json_tetap_jalan(self):
        respons = self.client.put("/tugas/1", json={"judul": "Via API"})

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.get_json()["judul"], "Via API")


if __name__ == "__main__":
    unittest.main()