import unittest

from src import konfigurasi
from src.pembatas import PembatasLogin


class TestPembatasLogin(unittest.TestCase):
    def setUp(self):
        self.jam = [1000.0]
        self.p = PembatasLogin(waktu=lambda: self.jam[0])

    def _gagal(self, kunci, kali):
        for _ in range(kali):
            self.p.catat_gagal(kunci)

    def test_awal_tidak_terkunci(self):
        self.assertEqual(self.p.sisa_kunci("a"), 0)

    def test_empat_gagal_belum_terkunci_lima_terkunci(self):
        self._gagal("a", 4)
        self.assertEqual(self.p.sisa_kunci("a"), 0)

        self._gagal("a", 1)
        self.assertEqual(self.p.sisa_kunci("a"), 300)

    def test_sisa_kunci_berkurang_dan_berakhir(self):
        self._gagal("a", 5)

        self.jam[0] += 299
        self.assertEqual(self.p.sisa_kunci("a"), 1)

        self.jam[0] += 1
        self.assertEqual(self.p.sisa_kunci("a"), 0)

    def test_setelah_kunci_berakhir_hitungan_mulai_dari_nol(self):
        self._gagal("a", 5)
        self.jam[0] += 300

        self._gagal("a", 4)

        self.assertEqual(self.p.sisa_kunci("a"), 0)

    def test_reset_menghapus_hitungan(self):
        self._gagal("a", 4)
        self.p.reset("a")

        self._gagal("a", 4)

        self.assertEqual(self.p.sisa_kunci("a"), 0)

    def test_reset_membuka_kunci(self):
        self._gagal("a", 5)
        self.p.reset("a")

        self.assertEqual(self.p.sisa_kunci("a"), 0)

    def test_alamat_berbeda_terpisah(self):
        self._gagal("a", 5)

        self.assertGreater(self.p.sisa_kunci("a"), 0)
        self.assertEqual(self.p.sisa_kunci("b"), 0)

    def test_kegagalan_lama_tidak_dihitung(self):
        self._gagal("a", 4)
        self.jam[0] += 301

        self._gagal("a", 1)

        self.assertEqual(self.p.sisa_kunci("a"), 0)

    def test_data_kedaluwarsa_dibersihkan(self):
        for i in range(50):
            self.p.catat_gagal(f"10.0.0.{i}")
        self.jam[0] += 301

        self.p.catat_gagal("baru")

        self.assertEqual(list(self.p._gagal), ["baru"])

    def test_pengaturan_sendiri(self):
        p = PembatasLogin(maks_gagal=2, kunci_detik=60, waktu=lambda: 0.0)

        p.catat_gagal("a")
        p.catat_gagal("a")

        self.assertEqual(p.sisa_kunci("a"), 60)

    def test_pengaturan_tidak_valid(self):
        with self.assertRaises(ValueError):
            PembatasLogin(maks_gagal=0)
        with self.assertRaises(ValueError):
            PembatasLogin(kunci_detik=0)


class TestAmbilProxy(unittest.TestCase):
    def test_bawaan_nol(self):
        self.assertEqual(konfigurasi.ambil_proxy({}), 0)
        self.assertEqual(konfigurasi.ambil_proxy({"TASKS_PROXY": "  "}), 0)

    def test_nilai_valid(self):
        self.assertEqual(konfigurasi.ambil_proxy({"TASKS_PROXY": "1"}), 1)
        self.assertEqual(konfigurasi.ambil_proxy({"TASKS_PROXY": " 5 "}), 5)
        self.assertEqual(konfigurasi.ambil_proxy({"TASKS_PROXY": "0"}), 0)

    def test_nilai_tidak_valid(self):
        for nilai in ["abc", "-1", "6", "1.5", "10", "01", "²"]:
            with self.subTest(nilai=nilai):
                with self.assertRaises(ValueError):
                    konfigurasi.ambil_proxy({"TASKS_PROXY": nilai})


if __name__ == "__main__":
    unittest.main()