import unittest

from src import tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestCekDatabase(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)

    def test_database_sehat(self):
        self.assertTrue(tasks.cek_database())

    def test_koneksi_ditutup(self):
        tasks.koneksi().close()

        self.assertFalse(tasks.cek_database())

    def test_tabel_hilang(self):
        tasks.koneksi().execute("DROP TABLE tugas")

        self.assertFalse(tasks.cek_database())


class TestHealth(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(password="", secret="", proxy=0).test_client()

    def test_sehat(self):
        respons = self.client.get("/health")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.get_json(), {"status": "ok"})

    def test_tidak_disimpan_di_cache(self):
        respons = self.client.get("/health")

        self.assertEqual(respons.headers["Cache-Control"], "no-store")

    def test_head_diizinkan(self):
        self.assertEqual(self.client.head("/health").status_code, 200)

    def test_post_ditolak(self):
        self.assertEqual(self.client.post("/health").status_code, 405)

    def test_database_ditutup_dijawab_503(self):
        tasks.koneksi().close()

        respons = self.client.get("/health")

        self.assertEqual(respons.status_code, 503)
        self.assertEqual(respons.get_json(), {"status": "error"})

    def test_tabel_hilang_dijawab_503(self):
        tasks.koneksi().execute("DROP TABLE tugas")

        self.assertEqual(self.client.get("/health").status_code, 503)

    def test_jawaban_error_tanpa_detail_internal(self):
        tasks.koneksi().close()

        isi = self.client.get("/health").get_data(as_text=True)

        self.assertNotIn("sqlite", isi.lower())
        self.assertNotIn("closed", isi.lower())


class TestHealthDenganLogin(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(password="rahasia", secret="kunci", proxy=0).test_client()

    def test_bebas_login(self):
        respons = self.client.get("/health")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.get_json(), {"status": "ok"})

    def test_tidak_membuat_cookie_sesi(self):
        respons = self.client.get("/health")

        self.assertNotIn("Set-Cookie", respons.headers)

    def test_halaman_lain_tetap_dilindungi(self):
        self.assertEqual(self.client.get("/").status_code, 303)
        self.assertEqual(self.client.get("/tugas").status_code, 401)

    def test_503_juga_tanpa_login(self):
        tasks.koneksi().close()

        self.assertEqual(self.client.get("/health").status_code, 503)


if __name__ == "__main__":
    unittest.main()