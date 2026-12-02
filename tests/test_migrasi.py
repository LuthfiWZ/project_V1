import io
import json
import unittest
from contextlib import redirect_stdout

from src import database
from src.migrasi import migrasi_json_ke_db
from tests.helpers import siapkan_data_sementara, siapkan_database_sementara


class Dasar(unittest.TestCase):
    def setUp(self):
        self.path = siapkan_data_sementara(self)
        self.conn = siapkan_database_sementara(self)

    def _tulis(self, data):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f)


class TestSisipkan(Dasar):
    def _tugas(self, id_tugas):
        return {"id": id_tugas, "judul": "A", "kategori": "", "prioritas": "sedang",
                "deadline": "2026-11-20", "selesai": False}

    def test_sisipkan_mempertahankan_id(self):
        self.assertTrue(database.sisipkan(self.conn, self._tugas(7)))

        self.assertEqual(database.ambil_satu(self.conn, 7)["judul"], "A")

    def test_sisipkan_id_ganda_diabaikan(self):
        database.sisipkan(self.conn, self._tugas(1))
        lain = self._tugas(1)
        lain["judul"] = "Timpa"

        self.assertFalse(database.sisipkan(self.conn, lain))
        self.assertEqual(database.ambil_satu(self.conn, 1)["judul"], "A")

    def test_tambah_setelah_sisipkan_melanjutkan_id(self):
        database.sisipkan(self.conn, self._tugas(5))

        baru = database.tambah(self.conn, "B", "2026-11-21")

        self.assertEqual(baru["id"], 6)


class TestMigrasi(Dasar):
    def test_migrasi_data_lengkap(self):
        self._tulis([
            {"id": 1, "judul": "Laporan", "kategori": "Basis Data",
             "prioritas": "tinggi", "deadline": "2026-11-20", "selesai": False},
            {"id": 3, "judul": "Kuis", "kategori": "", "prioritas": "rendah",
             "deadline": "2026-11-27", "selesai": False},
        ])

        hasil = migrasi_json_ke_db(self.path, self.conn)

        self.assertEqual(hasil, (2, 0))
        semua = database.ambil_semua(self.conn)
        self.assertEqual([t["id"] for t in semua], [1, 3])
        self.assertEqual(semua[0]["kategori"], "Basis Data")

    def test_data_lama_diberi_nilai_default(self):
        self._tulis([{"id": 1, "judul": "Lama", "deadline": "2026-11-20"}])

        migrasi_json_ke_db(self.path, self.conn)

        tugas = database.ambil_satu(self.conn, 1)
        self.assertEqual(tugas["kategori"], "")
        self.assertEqual(tugas["prioritas"], "sedang")
        self.assertIs(tugas["selesai"], False)

    def test_status_selesai_dipertahankan(self):
        self._tulis([{"id": 1, "judul": "A", "deadline": "2026-11-20", "selesai": True}])

        migrasi_json_ke_db(self.path, self.conn)

        self.assertIs(database.ambil_satu(self.conn, 1)["selesai"], True)

    def test_data_tidak_valid_dilewati(self):
        self._tulis([
            {"id": 1, "judul": "OK", "deadline": "2026-11-20"},
            {"id": 2, "judul": "X", "deadline": "besok"},
            {"id": 3, "judul": "  ", "deadline": "2026-11-20"},
            {"id": "4", "judul": "Y", "deadline": "2026-11-20"},
            {"id": 5, "judul": "Z", "deadline": "2026-11-20", "prioritas": "penting"},
        ])

        hasil = migrasi_json_ke_db(self.path, self.conn)

        self.assertEqual(hasil, (1, 4))
        self.assertEqual([t["id"] for t in database.ambil_semua(self.conn)], [1])

    def test_dijalankan_dua_kali_tidak_menggandakan(self):
        self._tulis([{"id": 1, "judul": "A", "deadline": "2026-11-20"}])

        migrasi_json_ke_db(self.path, self.conn)
        hasil = migrasi_json_ke_db(self.path, self.conn)

        self.assertEqual(hasil, (0, 1))
        self.assertEqual(len(database.ambil_semua(self.conn)), 1)

    def test_file_tidak_ada(self):
        self.assertEqual(migrasi_json_ke_db(self.path, self.conn), (0, 0))

    def test_file_rusak(self):
        self.path.write_text("bukan json", encoding="utf-8")

        with redirect_stdout(io.StringIO()):
            hasil = migrasi_json_ke_db(self.path, self.conn)

        self.assertEqual(hasil, (0, 0))
        self.assertEqual(database.ambil_semua(self.conn), [])

    def test_id_baru_melanjutkan_setelah_migrasi(self):
        self._tulis([
            {"id": 1, "judul": "A", "deadline": "2026-11-20"},
            {"id": 3, "judul": "B", "deadline": "2026-11-21"},
        ])

        migrasi_json_ke_db(self.path, self.conn)
        baru = database.tambah(self.conn, "C", "2026-11-22")

        self.assertEqual(baru["id"], 4)


class TestHelper(unittest.TestCase):
    def test_database_sementara_siap_dipakai(self):
        conn = siapkan_database_sementara(self)

        self.assertEqual(database.ambil_semua(conn), [])


if __name__ == "__main__":
    unittest.main()