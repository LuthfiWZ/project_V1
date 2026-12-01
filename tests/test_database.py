import tempfile
import unittest
from pathlib import Path

from src import database


class DasarDatabase(unittest.TestCase):
    def setUp(self):
        self.conn = database.sambungkan(":memory:")
        self.addCleanup(self.conn.close)


class TestTambahDanAmbil(DasarDatabase):
    def test_buat_tabel_dua_kali_aman(self):
        database.buat_tabel(self.conn)
        database.buat_tabel(self.conn)

        self.assertEqual(database.ambil_semua(self.conn), [])

    def test_tambah_mengembalikan_dict(self):
        hasil = database.tambah(
            self.conn, "Laporan", "2026-11-20", "Basis Data", "tinggi"
        )

        self.assertEqual(
            hasil,
            {
                "id": 1,
                "judul": "Laporan",
                "kategori": "Basis Data",
                "prioritas": "tinggi",
                "deadline": "2026-11-20",
                "selesai": False,
            },
        )

    def test_tambah_nilai_default(self):
        hasil = database.tambah(self.conn, "Laporan", "2026-11-20")

        self.assertEqual(hasil["kategori"], "")
        self.assertEqual(hasil["prioritas"], "sedang")
        self.assertIs(hasil["selesai"], False)

    def test_id_bertambah(self):
        a = database.tambah(self.conn, "A", "2026-11-20")
        b = database.tambah(self.conn, "B", "2026-11-21")

        self.assertEqual((a["id"], b["id"]), (1, 2))

    def test_ambil_semua_urut_id(self):
        database.tambah(self.conn, "A", "2026-11-20")
        database.tambah(self.conn, "B", "2026-11-21")

        hasil = database.ambil_semua(self.conn)

        self.assertEqual([t["judul"] for t in hasil], ["A", "B"])

    def test_ambil_semua_kosong(self):
        self.assertEqual(database.ambil_semua(self.conn), [])

    def test_ambil_satu(self):
        database.tambah(self.conn, "A", "2026-11-20")
        database.tambah(self.conn, "B", "2026-11-21")

        self.assertEqual(database.ambil_satu(self.conn, 2)["judul"], "B")

    def test_ambil_satu_tidak_ada(self):
        self.assertIsNone(database.ambil_satu(self.conn, 99))


class TestUbah(DasarDatabase):
    def setUp(self):
        super().setUp()
        database.tambah(self.conn, "Laporan", "2026-11-20", "Basis Data", "tinggi")

    def test_ubah_beberapa_kolom(self):
        hasil = database.ubah(
            self.conn, 1, judul="Laporan Akhir", deadline="2026-12-01"
        )

        self.assertEqual(hasil["judul"], "Laporan Akhir")
        self.assertEqual(hasil["deadline"], "2026-12-01")
        self.assertEqual(hasil["kategori"], "Basis Data")

    def test_ubah_selesai_boolean(self):
        hasil = database.ubah(self.conn, 1, selesai=True)
        self.assertIs(hasil["selesai"], True)

        hasil = database.ubah(self.conn, 1, selesai=False)
        self.assertIs(hasil["selesai"], False)

    def test_ubah_id_tidak_ada(self):
        self.assertIsNone(database.ubah(self.conn, 99, judul="X"))

    def test_ubah_kolom_asing_ditolak(self):
        for nama in ["id", "judul; DROP TABLE tugas", "warna"]:
            with self.subTest(nama=nama):
                with self.assertRaises(ValueError):
                    database.ubah(self.conn, 1, **{nama: "x"})

        # Tabel dan data tetap utuh
        self.assertEqual(database.ambil_satu(self.conn, 1)["judul"], "Laporan")

    def test_ubah_tanpa_kolom_mengembalikan_tugas(self):
        self.assertEqual(database.ubah(self.conn, 1)["judul"], "Laporan")


class TestHapus(DasarDatabase):
    def test_hapus(self):
        database.tambah(self.conn, "A", "2026-11-20")
        database.tambah(self.conn, "B", "2026-11-21")

        hasil = database.hapus(self.conn, 1)

        self.assertEqual(hasil["judul"], "A")
        self.assertEqual([t["id"] for t in database.ambil_semua(self.conn)], [2])

    def test_hapus_tidak_ada(self):
        database.tambah(self.conn, "A", "2026-11-20")

        self.assertIsNone(database.hapus(self.conn, 99))
        self.assertEqual(len(database.ambil_semua(self.conn)), 1)

    def test_id_tidak_dipakai_ulang(self):
        database.tambah(self.conn, "A", "2026-11-20")
        database.tambah(self.conn, "B", "2026-11-21")
        database.hapus(self.conn, 2)

        baru = database.tambah(self.conn, "C", "2026-11-22")

        self.assertEqual(baru["id"], 3)


class TestFileDatabase(unittest.TestCase):
    def test_data_bertahan_di_file(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "sub" / "tes.db"

        conn = database.sambungkan(path)
        self.addCleanup(conn.close)
        database.tambah(conn, "Laporan", "2026-11-20")
        conn.close()

        conn2 = database.sambungkan(path)
        self.addCleanup(conn2.close)
        self.assertEqual(database.ambil_semua(conn2)[0]["judul"], "Laporan")


if __name__ == "__main__":
    unittest.main()