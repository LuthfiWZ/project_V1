import unittest

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestTasksMemakaiSql(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2026-11-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-11-27", "Algoritma", "sedang")
        tasks.tambah_tugas("Diskon 100%", "2026-12-01", "", "rendah")
        tasks.tandai_selesai(1)

    def test_cari_membaca_dari_database_bukan_memori(self):
        tasks.daftar_tugas.clear()  # salinan memori sengaja dikosongkan

        hasil = tasks.cari_tugas("kuis")

        self.assertEqual([t["id"] for t in hasil], [2])

    def test_filter_membaca_dari_database_bukan_memori(self):
        tasks.daftar_tugas.clear()

        hasil = tasks.filter_tugas(status="selesai")

        self.assertEqual([t["id"] for t in hasil], [1])

    def test_hasil_berbentuk_dict_dengan_boolean(self):
        tugas = tasks.cari_tugas("laporan")[0]

        self.assertIs(tugas["selesai"], True)
        self.assertEqual(tugas["kategori"], "Basis Data")

    def test_persen_dicari_apa_adanya(self):
        self.assertEqual([t["id"] for t in tasks.cari_tugas("%")], [3])

    def test_api_q_persen(self):
        respons = self.client.get("/tugas?q=%25")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual([t["id"] for t in respons.get_json()], [3])

    def test_api_gabungan_tetap_benar(self):
        respons = self.client.get("/tugas?q=basis&status=selesai")

        self.assertEqual([t["id"] for t in respons.get_json()], [1])

    def test_perubahan_langsung_terlihat_di_pencarian(self):
        tasks.ubah_tugas(2, judul="Ujian Algoritma")

        self.assertEqual(tasks.cari_tugas("kuis"), [])
        self.assertEqual([t["id"] for t in tasks.cari_tugas("ujian")], [2])


if __name__ == "__main__":
    unittest.main()