import unittest
from pathlib import Path

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara

FILE_DOKUMENTASI = Path(__file__).resolve().parent.parent / "docs" / "api.md"


class TestFilterApi(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2026-11-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-11-27", "Algoritma", "sedang")
        tasks.tambah_tugas("Presentasi Jaringan", "2026-11-25", "Jaringan", "rendah")
        tasks.tandai_selesai(1)

    def _id_hasil(self, url):
        respons = self.client.get(url)
        self.assertEqual(respons.status_code, 200)
        return [t["id"] for t in respons.get_json()]

    def test_tanpa_query_mengembalikan_semua(self):
        self.assertEqual(self._id_hasil("/tugas"), [1, 2, 3])

    def test_filter_kategori(self):
        self.assertEqual(self._id_hasil("/tugas?kategori=basis data"), [1])

    def test_filter_prioritas(self):
        self.assertEqual(self._id_hasil("/tugas?prioritas=rendah"), [3])

    def test_filter_status_selesai(self):
        self.assertEqual(self._id_hasil("/tugas?status=selesai"), [1])

    def test_filter_status_belum(self):
        self.assertEqual(self._id_hasil("/tugas?status=belum"), [2, 3])

    def test_cari_dengan_q(self):
        self.assertEqual(self._id_hasil("/tugas?q=KUIS"), [2])

    def test_gabungan_filter(self):
        url = "/tugas?status=belum&prioritas=sedang"
        self.assertEqual(self._id_hasil(url), [2])

    def test_gabungan_q_dan_filter(self):
        # Laporan (id 1) sudah selesai, jadi tidak lolos status=belum
        self.assertEqual(self._id_hasil("/tugas?q=laporan&status=belum"), [])
        self.assertEqual(self._id_hasil("/tugas?q=laporan&status=selesai"), [1])

    def test_tidak_ada_hasil_mengembalikan_list_kosong(self):
        self.assertEqual(self._id_hasil("/tugas?q=zzz"), [])

    def test_prioritas_salah(self):
        respons = self.client.get("/tugas?prioritas=penting")

        self.assertEqual(respons.status_code, 400)
        self.assertIn("Prioritas", respons.get_json()["error"])

    def test_status_salah(self):
        respons = self.client.get("/tugas?status=setengah")

        self.assertEqual(respons.status_code, 400)
        self.assertIn("Status", respons.get_json()["error"])

    def test_dokumentasi_menyebut_parameter_query(self):
        isi = FILE_DOKUMENTASI.read_text(encoding="utf-8")

        for parameter in ["kategori", "prioritas", "status", "q"]:
            with self.subTest(parameter=parameter):
                self.assertIn(f"`{parameter}`", isi)


if __name__ == "__main__":
    unittest.main()