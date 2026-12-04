import unittest
from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parent.parent


def baca(nama):
    return (FOLDER_PROYEK / nama).read_text(encoding="utf-8")


class TestDokumentasi(unittest.TestCase):
    def test_penyimpanan_menjelaskan_sqlite_dan_migrasi(self):
        isi = baca("docs/penyimpanan.md")

        for kata in ["SQLite", "tasks.db", "user_version", "AUTOINCREMENT"]:
            with self.subTest(kata=kata):
                self.assertIn(kata, isi)

    def test_readme_menyebut_sqlite_dan_menaut_dokumen(self):
        isi = baca("README.md")

        self.assertIn("SQLite", isi)
        self.assertIn("docs/penyimpanan.md", isi)

    def test_api_menjelaskan_id_tidak_dipakai_ulang(self):
        self.assertIn("tidak dipakai ulang", baca("docs/api.md"))

    def test_database_tidak_masuk_git(self):
        self.assertIn("data/tasks.db", baca(".gitignore"))


if __name__ == "__main__":
    unittest.main()