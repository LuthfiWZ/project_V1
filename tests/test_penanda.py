import unittest
from datetime import date

from src import tasks
from src.api import create_app
from src.deadline import status_deadline
from tests.helpers import siapkan_data_sementara

HARI_INI = date(2026, 12, 21)


class TestStatusDeadline(unittest.TestCase):
    def _status(self, deadline, selesai=False):
        return status_deadline(deadline, selesai, HARI_INI)

    def test_kemarin_terlambat(self):
        self.assertEqual(self._status("2026-12-20"), "terlambat")

    def test_jauh_di_masa_lalu_terlambat(self):
        self.assertEqual(self._status("2020-01-01"), "terlambat")

    def test_hari_ini_segera(self):
        self.assertEqual(self._status("2026-12-21"), "segera")

    def test_tiga_hari_lagi_segera(self):
        self.assertEqual(self._status("2026-12-24"), "segera")

    def test_empat_hari_lagi_tanpa_penanda(self):
        self.assertEqual(self._status("2026-12-25"), "")

    def test_selesai_tidak_diberi_penanda(self):
        self.assertEqual(self._status("2020-01-01", selesai=True), "")
        self.assertEqual(self._status("2026-12-21", selesai=True), "")

    def test_format_salah_tanpa_penanda(self):
        for teks in ["besok", "", None, "21-12-2026"]:
            with self.subTest(teks=teks):
                self.assertEqual(self._status(teks), "")

    def test_batas_pergantian_tahun(self):
        self.assertEqual(status_deadline("2027-01-01", False, date(2026, 12, 30)), "segera")
        self.assertEqual(status_deadline("2027-01-03", False, date(2026, 12, 30)), "")

    def test_tanpa_hari_ini_memakai_tanggal_komputer(self):
        self.assertEqual(status_deadline("2000-01-01", False), "terlambat")
        self.assertEqual(status_deadline("2999-01-01", False), "")


class TestPenandaDiHalaman(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(sekarang=lambda: HARI_INI).test_client()
        tasks.tambah_tugas("Tugas Terlambat", "2026-12-20")
        tasks.tambah_tugas("Tugas Segera", "2026-12-22")
        tasks.tambah_tugas("Tugas Santai", "2027-01-30")
        tasks.tambah_tugas("Tugas Lama Selesai", "2026-12-19")
        tasks.tandai_selesai(4)

    def _halaman(self):
        return self.client.get("/").get_data(as_text=True)

    def test_lencana_terlambat_dan_segera(self):
        halaman = self._halaman()

        self.assertEqual(
            halaman.count('<span class="lencana terlambat">Terlambat</span>'), 1
        )
        self.assertEqual(halaman.count('<span class="lencana segera">Segera</span>'), 1)

    def test_baris_diberi_kelas_sesuai_penanda(self):
        halaman = self._halaman()

        self.assertEqual(halaman.count('<tr class="terlambat">'), 1)
        self.assertEqual(halaman.count('<tr class="segera">'), 1)
        self.assertEqual(halaman.count('<tr class="selesai">'), 1)

    def test_tugas_selesai_dan_santai_tanpa_lencana(self):
        halaman = self._halaman()

        self.assertEqual(halaman.count('class="lencana'), 2)

    def test_menandai_selesai_menghilangkan_penanda(self):
        self.client.post("/selesai/1")

        halaman = self._halaman()

        self.assertNotIn("Terlambat</span>", halaman)
        self.assertEqual(halaman.count('<tr class="selesai">'), 2)

    def test_penanda_tidak_ikut_tersimpan_atau_bocor_ke_json(self):
        self._halaman()

        self.assertNotIn("penanda", tasks.semua_tugas()[0])
        respons = self.client.get("/tugas")
        self.assertNotIn("penanda", respons.get_json()[0])

    def test_halaman_tanpa_tugas_tetap_jalan(self):
        for id_tugas in [1, 2, 3, 4]:
            tasks.hapus_tugas(id_tugas)

        halaman = self._halaman()

        self.assertIn("Belum ada tugas.", halaman)

    def test_create_app_tanpa_argumen_tetap_jalan(self):
        respons = create_app().test_client().get("/")

        self.assertEqual(respons.status_code, 200)


if __name__ == "__main__":
    unittest.main()