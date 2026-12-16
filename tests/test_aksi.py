import unittest

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestTombolAksi(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app().test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2026-12-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-12-21")

    def test_tabel_punya_kolom_aksi_dan_tombol_hapus(self):
        halaman = self.client.get("/").get_data(as_text=True)

        self.assertIn("<th>Aksi</th>", halaman)
        self.assertIn('action="/hapus/1"', halaman)
        self.assertIn('action="/hapus/2"', halaman)

    def test_tombol_selesai_hanya_untuk_tugas_belum_selesai(self):
        tasks.tandai_selesai(1)

        halaman = self.client.get("/").get_data(as_text=True)

        self.assertNotIn('action="/selesai/1"', halaman)
        self.assertIn('action="/selesai/2"', halaman)

    def test_selesai_berhasil(self):
        respons = self.client.post("/selesai/1")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("pesan=selesai", respons.headers["Location"])
        self.assertIs(tasks.ambil_tugas(1)["selesai"], True)
        self.assertIs(tasks.ambil_tugas(2)["selesai"], False)

    def test_selesai_tampil_pesan_setelah_redirect(self):
        respons = self.client.post("/selesai/1", follow_redirects=True)

        halaman = respons.get_data(as_text=True)
        self.assertEqual(respons.status_code, 200)
        self.assertIn("Tugas ditandai selesai.", halaman)

    def test_selesai_dua_kali_aman(self):
        self.client.post("/selesai/1")
        respons = self.client.post("/selesai/1")

        self.assertEqual(respons.status_code, 303)
        self.assertIs(tasks.ambil_tugas(1)["selesai"], True)

    def test_selesai_id_tidak_ada(self):
        respons = self.client.post("/selesai/99", follow_redirects=True)

        self.assertIn("Tugas tidak ditemukan.", respons.get_data(as_text=True))
        self.assertEqual(len(tasks.semua_tugas()), 2)

    def test_hapus_berhasil(self):
        respons = self.client.post("/hapus/1")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("pesan=dihapus", respons.headers["Location"])
        self.assertEqual([t["id"] for t in tasks.semua_tugas()], [2])

    def test_hapus_tampil_pesan_dan_tugas_hilang(self):
        respons = self.client.post("/hapus/1", follow_redirects=True)

        halaman = respons.get_data(as_text=True)
        self.assertIn("Tugas berhasil dihapus.", halaman)
        self.assertNotIn("Laporan Basis Data", halaman)
        self.assertIn("Kuis Algoritma", halaman)

    def test_hapus_id_tidak_ada(self):
        respons = self.client.post("/hapus/99", follow_redirects=True)

        self.assertIn("Tugas tidak ditemukan.", respons.get_data(as_text=True))
        self.assertEqual(len(tasks.semua_tugas()), 2)

    def test_hapus_id_tidak_dipakai_ulang(self):
        self.client.post("/hapus/2")

        baru = tasks.tambah_tugas("Presentasi", "2026-12-22")

        self.assertEqual(baru["id"], 3)

    def test_aksi_lewat_get_ditolak(self):
        for alamat in ["/selesai/1", "/hapus/1"]:
            with self.subTest(alamat=alamat):
                self.assertEqual(self.client.get(alamat).status_code, 405)

        self.assertEqual(len(tasks.semua_tugas()), 2)
        self.assertIs(tasks.ambil_tugas(1)["selesai"], False)

    def test_id_bukan_angka(self):
        self.assertEqual(self.client.post("/hapus/abc").status_code, 404)
        self.assertEqual(self.client.post("/selesai/abc").status_code, 404)

    def test_pesan_galat_hanya_dari_kode_yang_dikenal(self):
        halaman = self.client.get("/?pesan=<b>palsu</b>").get_data(as_text=True)

        self.assertNotIn("palsu", halaman)
        self.assertNotIn("Tugas tidak ditemukan.", halaman)

    def test_endpoint_json_tetap_jalan(self):
        self.assertEqual(self.client.delete("/tugas/1").status_code, 200)
        self.assertEqual(
            self.client.put("/tugas/2", json={"selesai": True}).status_code, 200
        )


if __name__ == "__main__":
    unittest.main()