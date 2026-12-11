import unittest

from src import database, tasks
from tests.helpers import siapkan_data_sementara


class TestTanpaSalinanMemori(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        database.tambah(tasks.koneksi(), "Laporan", "2026-12-20", "Basis Data", "tinggi")

    def test_variabel_daftar_tugas_sudah_dihapus(self):
        self.assertFalse(hasattr(tasks, "daftar_tugas"))

    def test_ubah_tugas_yang_ditambah_langsung_ke_database(self):
        hasil = tasks.ubah_tugas(1, judul="Laporan Akhir")

        self.assertEqual(hasil["judul"], "Laporan Akhir")
        self.assertEqual(tasks.ambil_tugas(1)["judul"], "Laporan Akhir")

    def test_tandai_selesai_langsung_ke_database(self):
        hasil = tasks.tandai_selesai(1)

        self.assertIs(hasil["selesai"], True)
        self.assertIs(tasks.ambil_tugas(1)["selesai"], True)

    def test_hapus_tugas_yang_ditambah_langsung_ke_database(self):
        hasil = tasks.hapus_tugas(1)

        self.assertEqual(hasil["judul"], "Laporan")
        self.assertEqual(tasks.semua_tugas(), [])

    def test_id_tidak_ada(self):
        self.assertIsNone(tasks.ubah_tugas(99, judul="X"))
        self.assertIsNone(tasks.tandai_selesai(99))
        self.assertIsNone(tasks.hapus_tugas(99))
        self.assertEqual(len(tasks.semua_tugas()), 1)

    def test_ubah_tidak_valid_tidak_mengubah_apa_pun(self):
        with self.assertRaises(ValueError):
            tasks.ubah_tugas(1, judul="Baru", deadline="besok")

        tugas = tasks.ambil_tugas(1)
        self.assertEqual(tugas["judul"], "Laporan")
        self.assertEqual(tugas["deadline"], "2026-12-20")

    def test_hasil_tambah_sama_dengan_isi_database(self):
        baru = tasks.tambah_tugas("Kuis", "2026-12-21")

        self.assertEqual(baru, tasks.ambil_tugas(baru["id"]))


if __name__ == "__main__":
    unittest.main()