import unittest

from src import konfigurasi, tasks
from src.api import create_app
from tests.helpers import siapkan_data_sementara


class TestKonfigurasiLogin(unittest.TestCase):
    def test_password_bawaan_kosong(self):
        self.assertEqual(konfigurasi.ambil_password({}), "")
        self.assertEqual(konfigurasi.ambil_password({"TASKS_PASSWORD": "   "}), "")

    def test_password_dibaca_apa_adanya(self):
        self.assertEqual(konfigurasi.ambil_password({"TASKS_PASSWORD": " abc "}), " abc ")

    def test_secret(self):
        self.assertEqual(konfigurasi.ambil_secret({}), "")
        self.assertEqual(konfigurasi.ambil_secret({"TASKS_SECRET": " k "}), "k")


class TanpaLogin(unittest.TestCase):
    def test_tanpa_password_aplikasi_terbuka(self):
        siapkan_data_sementara(self)
        client = create_app(password="", secret="").test_client()

        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(client.get("/login").status_code, 303)
        respons = client.post("/tambah", data={"judul": "A", "deadline": "2027-01-05"})
        self.assertEqual(respons.status_code, 303)
        self.assertEqual(len(tasks.semua_tugas()), 1)

    def test_halaman_tanpa_login_tidak_punya_token(self):
        siapkan_data_sementara(self)
        client = create_app(password="").test_client()

        self.assertNotIn("csrf_token", client.get("/").get_data(as_text=True))


class DasarLogin(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(password="rahasia", secret="kunci-uji").test_client()

    def _token(self):
        with self.client.session_transaction() as sesi:
            return sesi.get("csrf", "")

    def _masuk(self, password="rahasia"):
        self.client.get("/login")
        return self.client.post(
            "/login", data={"password": password, "csrf_token": self._token()}
        )


class TestBelumLogin(DasarLogin):
    def test_halaman_diarahkan_ke_login(self):
        respons = self.client.get("/")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("/login", respons.headers["Location"])

    def test_api_dijawab_401(self):
        respons = self.client.get("/tugas")

        self.assertEqual(respons.status_code, 401)
        self.assertIn("error", respons.get_json())

    def test_post_tanpa_login_tidak_menambah_data(self):
        respons = self.client.post("/tambah", data={"judul": "A", "deadline": "2027-01-05"})

        self.assertEqual(respons.status_code, 303)
        self.assertEqual(tasks.semua_tugas(), [])

    def test_css_tetap_bisa_diakses(self):
        respons = self.client.get("/static/style.css")
        self.addCleanup(respons.close)

        self.assertEqual(respons.status_code, 200)

    def test_halaman_login_punya_form_dan_token(self):
        respons = self.client.get("/login")

        halaman = respons.get_data(as_text=True)
        self.assertEqual(respons.status_code, 200)
        self.assertIn('name="password"', halaman)
        self.assertIn('name="csrf_token"', halaman)


class TestProsesLogin(DasarLogin):
    def test_login_benar(self):
        respons = self._masuk()

        self.assertEqual(respons.status_code, 303)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/tugas").status_code, 200)

    def test_login_salah(self):
        respons = self._masuk("salah")

        self.assertEqual(respons.status_code, 401)
        self.assertIn("Kata sandi salah.", respons.get_data(as_text=True))
        self.assertEqual(self.client.get("/").status_code, 303)

    def test_login_tanpa_token_ditolak(self):
        self.client.get("/login")

        respons = self.client.post("/login", data={"password": "rahasia"})

        self.assertEqual(respons.status_code, 403)
        self.assertEqual(self.client.get("/").status_code, 303)

    def test_token_berganti_setelah_login(self):
        self.client.get("/login")
        sebelum = self._token()

        self._masuk()

        self.assertNotEqual(sebelum, self._token())

    def test_password_non_ascii(self):
        client = create_app(password="sandí✓", secret="k").test_client()
        client.get("/login")
        with client.session_transaction() as sesi:
            token = sesi["csrf"]

        salah = client.post("/login", data={"password": "sandi✗", "csrf_token": token})
        benar = client.post("/login", data={"password": "sandí✓", "csrf_token": token})

        self.assertEqual(salah.status_code, 401)
        self.assertEqual(benar.status_code, 303)

    def test_cookie_httponly_dan_samesite(self):
        respons = self._masuk()

        cookie = respons.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_tanpa_secret_tetap_jalan(self):
        client = create_app(password="x", secret="").test_client()

        self.assertEqual(client.get("/login").status_code, 200)

    def test_sudah_masuk_login_diarahkan_ke_beranda(self):
        self._masuk()

        self.assertEqual(self.client.get("/login").status_code, 303)


class TestCsrfHalaman(DasarLogin):
    def setUp(self):
        super().setUp()
        self._masuk()
        tasks.tambah_tugas("Laporan", "2027-01-05")

    def test_semua_form_punya_token(self):
        halaman = self.client.get("/").get_data(as_text=True)

        # keluar, tambah, selesai/1, hapus/1
        self.assertEqual(halaman.count('name="csrf_token"'), 4)
        self.assertIn(f'value="{self._token()}"', halaman)

    def test_form_ubah_punya_token(self):
        halaman = self.client.get("/ubah/1").get_data(as_text=True)

        self.assertIn('name="csrf_token"', halaman)

    def test_post_tanpa_token_ditolak(self):
        for alamat, data in [
            ("/tambah", {"judul": "B", "deadline": "2027-01-06"}),
            ("/selesai/1", {}),
            ("/hapus/1", {}),
            ("/ubah/1", {"judul": "X", "deadline": "2027-01-06"}),
            ("/logout", {}),
        ]:
            with self.subTest(alamat=alamat):
                self.assertEqual(self.client.post(alamat, data=data).status_code, 403)

        tugas = tasks.semua_tugas()
        self.assertEqual([t["judul"] for t in tugas], ["Laporan"])
        self.assertFalse(tugas[0]["selesai"])

    def test_post_token_salah_ditolak(self):
        respons = self.client.post("/hapus/1", data={"csrf_token": "palsu"})

        self.assertEqual(respons.status_code, 403)
        self.assertEqual(len(tasks.semua_tugas()), 1)

    def test_post_token_benar_diterima(self):
        token = self._token()

        tambah = self.client.post(
            "/tambah",
            data={"judul": "B", "deadline": "2027-01-06", "csrf_token": token},
        )
        selesai = self.client.post("/selesai/1", data={"csrf_token": token})
        ubah = self.client.post(
            "/ubah/1",
            data={"judul": "Baru", "deadline": "2027-01-06", "csrf_token": token},
        )
        hapus = self.client.post("/hapus/2", data={"csrf_token": token})

        for respons in (tambah, selesai, ubah, hapus):
            self.assertEqual(respons.status_code, 303)
        self.assertEqual([t["judul"] for t in tasks.semua_tugas()], ["Baru"])
        self.assertIs(tasks.ambil_tugas(1)["selesai"], True)

    def test_get_tidak_butuh_token(self):
        self.assertEqual(self.client.get("/ubah/1").status_code, 200)

    def test_logout(self):
        respons = self.client.post("/logout", data={"csrf_token": self._token()})

        self.assertEqual(respons.status_code, 303)
        self.assertIn("/login", respons.headers["Location"])
        self.assertEqual(self.client.get("/").status_code, 303)


class TestCsrfApi(DasarLogin):
    def setUp(self):
        super().setUp()
        self._masuk()
        tasks.tambah_tugas("Laporan", "2027-01-05")

    def _kepala(self):
        return {"X-CSRF-Token": self._token()}

    def test_post_json_tanpa_header_ditolak(self):
        respons = self.client.post("/tugas", json={"judul": "B", "deadline": "2027-01-06"})

        self.assertEqual(respons.status_code, 403)
        self.assertEqual(len(tasks.semua_tugas()), 1)

    def test_post_json_dengan_header(self):
        respons = self.client.post(
            "/tugas", json={"judul": "B", "deadline": "2027-01-06"}, headers=self._kepala()
        )

        self.assertEqual(respons.status_code, 201)

    def test_put_dan_delete_butuh_header(self):
        self.assertEqual(self.client.put("/tugas/1", json={"selesai": True}).status_code, 403)
        self.assertEqual(self.client.delete("/tugas/1").status_code, 403)
        self.assertEqual(len(tasks.semua_tugas()), 1)
        self.assertIs(tasks.ambil_tugas(1)["selesai"], False)

        put = self.client.put("/tugas/1", json={"selesai": True}, headers=self._kepala())
        hapus = self.client.delete("/tugas/1", headers=self._kepala())

        self.assertEqual(put.status_code, 200)
        self.assertEqual(hapus.status_code, 200)

    def test_get_api_tidak_butuh_header(self):
        self.assertEqual(self.client.get("/tugas/1").status_code, 200)


if __name__ == "__main__":
    unittest.main()