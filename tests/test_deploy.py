import re
import unittest
from pathlib import Path

from src import tasks, wsgi
from tests.helpers import siapkan_data_sementara

FOLDER_PROYEK = Path(__file__).resolve().parent.parent


def _baca(nama):
    return (FOLDER_PROYEK / nama).read_text(encoding="utf-8")


class TestBerkasDeploy(unittest.TestCase):
    def test_procfile_menjalankan_gunicorn_ke_wsgi(self):
        baris = _baca("Procfile").strip().splitlines()

        self.assertEqual(len(baris), 1)
        self.assertTrue(baris[0].startswith("web: gunicorn "))
        self.assertIn("$PORT", baris[0])
        self.assertIn('"src.wsgi:buat_aplikasi()"', baris[0])
        self.assertIn("--workers 1", baris[0])

    def test_target_procfile_ada_dan_bisa_dipanggil(self):
        cocok = re.search(r'"(src\.wsgi):(\w+)\(\)"', _baca("Procfile"))

        self.assertIsNotNone(cocok)
        self.assertTrue(callable(getattr(wsgi, cocok.group(2))))

    def test_gunicorn_ada_di_requirements_kecuali_windows(self):
        baris = [b for b in _baca("requirements.txt").splitlines() if "gunicorn" in b]

        self.assertEqual(len(baris), 1)
        self.assertIn("win32", baris[0])

    def test_flask_masih_ada_di_requirements(self):
        self.assertIn("Flask", _baca("requirements.txt"))

    def test_dokumen_deploy_menjelaskan_hal_penting(self):
        isi = _baca("docs/deploy.md")

        for kata in ["TASKS_PASSWORD", "TASKS_SECRET", "TASKS_DB", "Procfile", "PORT"]:
            with self.subTest(kata=kata):
                self.assertIn(kata, isi)

    def test_readme_menaut_panduan_deploy(self):
        self.assertIn("docs/deploy.md", _baca("README.md"))


class TestBuatAplikasi(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)

    def _env(self, **lain):
        return {"TASKS_PASSWORD": "rahasia", "TASKS_SECRET": "kunci", **lain}

    def test_tanpa_password_ditolak(self):
        for env in [{"TASKS_SECRET": "kunci"}, self._env(TASKS_PASSWORD="  ")]:
            with self.subTest(env=env):
                with self.assertRaises(RuntimeError) as konteks:
                    wsgi.buat_aplikasi(env, aktifkan_log=False)
                self.assertIn("TASKS_PASSWORD", str(konteks.exception))

    def test_tanpa_secret_ditolak(self):
        with self.assertRaises(RuntimeError) as konteks:
            wsgi.buat_aplikasi({"TASKS_PASSWORD": "rahasia"}, aktifkan_log=False)

        self.assertIn("TASKS_SECRET", str(konteks.exception))

    def test_aplikasi_dilindungi_login(self):
        app = wsgi.buat_aplikasi(self._env(), aktifkan_log=False)
        client = app.test_client()

        self.assertEqual(client.get("/").status_code, 303)
        self.assertEqual(client.get("/tugas").status_code, 401)
        self.assertEqual(client.get("/login").status_code, 200)

    def test_database_disiapkan_dan_json_lama_dimigrasi(self):
        with open(tasks.FILE_DATA, "w", encoding="utf-8") as f:
            f.write('[{"id": 5, "judul": "Lama", "deadline": "2027-01-05"}]')

        wsgi.buat_aplikasi(self._env(), aktifkan_log=False)

        self.assertEqual([t["id"] for t in tasks.semua_tugas()], [5])

    def test_tanpa_argumen_membaca_environment(self):
        # Environment asli test tidak berisi password, jadi harus ditolak
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                wsgi.buat_aplikasi(aktifkan_log=False)


if __name__ == "__main__":
    unittest.main()