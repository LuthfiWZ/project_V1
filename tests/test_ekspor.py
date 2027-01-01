import csv
import io
import unittest

from src import tasks
from src.api import create_app
from src.ekspor import HEADER, amankan_sel, buat_csv
from tests.helpers import siapkan_data_sementara


def _baris(teks):
    return list(csv.reader(io.StringIO(teks.lstrip("\ufeff"), newline="")))


class TestAmankanSel(unittest.TestCase):
    def test_awal_berbahaya_diberi_awalan(self):
        for teks in ["=1+1", "+1", "-1", "@SUM(A1)", "\tx", "\rx", "\nx"]:
            with self.subTest(teks=teks):
                self.assertEqual(amankan_sel(teks), "'" + teks)

    def test_teks_biasa_tidak_berubah(self):
        for teks in ["Laporan", "a=b", "2027-01-05", "", "Ö 100%"]:
            with self.subTest(teks=teks):
                self.assertEqual(amankan_sel(teks), teks)


class TestBuatCsv(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)

    def _csv(self):
        return buat_csv(tasks.semua_tugas())

    def test_diawali_bom(self):
        self.assertTrue(self._csv().startswith("\ufeff"))

    def test_kosong_hanya_header(self):
        self.assertEqual(_baris(self._csv()), [list(HEADER)])

    def test_isi_dan_status(self):
        tasks.tambah_tugas("Laporan", "2027-01-05", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis", "2027-01-06")
        tasks.tandai_selesai(1)

        baris = _baris(self._csv())

        self.assertEqual(
            baris[1], ["1", "Laporan", "Basis Data", "tinggi", "2027-01-05", "Selesai"]
        )
        self.assertEqual(baris[2], ["2", "Kuis", "", "sedang", "2027-01-06", "Belum"])

    def test_koma_kutip_dan_baris_baru_kembali_utuh(self):
        judul = 'Tugas, "spesial"\nbaris dua'
        tasks.tambah_tugas(judul, "2027-01-05")

        self.assertEqual(_baris(self._csv())[1][1], judul)

    def test_huruf_beraksen_utuh(self):
        tasks.tambah_tugas("Ujian Fisika Ω é", "2027-01-05")

        self.assertEqual(_baris(self._csv())[1][1], "Ujian Fisika Ω é")

    def test_rumus_diamankan(self):
        tasks.tambah_tugas('=HYPERLINK("http://x")', "2027-01-05", "@kategori")

        baris = _baris(self._csv())[1]

        self.assertTrue(baris[1].startswith("'="))
        self.assertEqual(baris[2], "'@kategori")


class TestRuteEkspor(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(password="", secret="", proxy=0).test_client()
        tasks.tambah_tugas("Laporan Basis Data", "2027-01-05", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2027-01-06", "Algoritma", "sedang")
        tasks.tandai_selesai(1)

    def _judul(self, url):
        respons = self.client.get(url)
        self.assertEqual(respons.status_code, 200)
        return [b[1] for b in _baris(respons.get_data(as_text=True))[1:]]

    def test_header_respons(self):
        respons = self.client.get("/ekspor.csv")

        self.assertEqual(respons.status_code, 200)
        self.assertEqual(respons.headers["Content-Type"], "text/csv; charset=utf-8")
        self.assertEqual(
            respons.headers["Content-Disposition"], 'attachment; filename="tugas.csv"'
        )
        self.assertEqual(respons.headers["Cache-Control"], "no-store")
        self.assertTrue(respons.get_data(as_text=True).startswith("\ufeff"))

    def test_tanpa_filter_semua_tugas(self):
        self.assertEqual(
            self._judul("/ekspor.csv"), ["Laporan Basis Data", "Kuis Algoritma"]
        )

    def test_mengikuti_filter(self):
        self.assertEqual(self._judul("/ekspor.csv?status=selesai"), ["Laporan Basis Data"])
        self.assertEqual(self._judul("/ekspor.csv?q=kuis"), ["Kuis Algoritma"])
        self.assertEqual(self._judul("/ekspor.csv?prioritas=tinggi"), ["Laporan Basis Data"])
        self.assertEqual(self._judul("/ekspor.csv?kategori=algoritma"), ["Kuis Algoritma"])

    def test_filter_gabungan_tanpa_hasil_hanya_header(self):
        self.assertEqual(self._judul("/ekspor.csv?q=kuis&status=selesai"), [])

    def test_filter_salah_dijawab_400(self):
        for url in ["/ekspor.csv?prioritas=penting", "/ekspor.csv?status=setengah"]:
            with self.subTest(url=url):
                respons = self.client.get(url)
                self.assertEqual(respons.status_code, 400)
                self.assertIn("error", respons.get_json())

    def test_post_ditolak(self):
        self.assertEqual(self.client.post("/ekspor.csv").status_code, 405)

    def test_halaman_punya_tautan_unduh(self):
        halaman = self.client.get("/").get_data(as_text=True)

        self.assertIn('href="/ekspor.csv"', halaman)
        self.assertIn("Unduh CSV", halaman)

    def test_tautan_mengikuti_filter(self):
        halaman = self.client.get("/?q=kuis").get_data(as_text=True)

        self.assertIn('href="/ekspor.csv?q=kuis"', halaman)

    def test_endpoint_json_tetap_jalan(self):
        self.assertEqual(len(self.client.get("/tugas").get_json()), 2)


class TestEksporDenganLogin(unittest.TestCase):
    def setUp(self):
        siapkan_data_sementara(self)
        self.client = create_app(password="rahasia", secret="kunci", proxy=0).test_client()
        tasks.tambah_tugas("Laporan", "2027-01-05")

    def test_belum_login_diarahkan(self):
        respons = self.client.get("/ekspor.csv")

        self.assertEqual(respons.status_code, 303)
        self.assertIn("/login", respons.headers["Location"])

    def test_setelah_login_bisa_unduh(self):
        self.client.get("/login")
        with self.client.session_transaction() as sesi:
            token = sesi["csrf"]
        self.client.post("/login", data={"password": "rahasia", "csrf_token": token})

        respons = self.client.get("/ekspor.csv")

        self.assertEqual(respons.status_code, 200)
        self.assertIn("Laporan", respons.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()