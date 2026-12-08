import unittest

from src import database, tasks
from tests.helpers import siapkan_data_sementara, siapkan_database_sementara


def _id(daftar):
    return [t["id"] for t in daftar]


class DasarCari(unittest.TestCase):
    def setUp(self):
        self.conn = siapkan_database_sementara(self)
        tambah = lambda *a: database.tambah(self.conn, *a)
        tambah("Laporan Basis Data", "2026-11-20", "Basis Data", "tinggi")
        tambah("Kuis Algoritma", "2026-11-27", "Algoritma", "sedang")
        tambah("Presentasi Jaringan", "2026-11-25", "Jaringan", "rendah")
        tambah("Diskon 100%", "2026-12-01", "", "sedang")
        tambah("Tugas_1", "2026-12-02", "", "sedang")
        database.ubah(self.conn, 1, selesai=True)


class TestCari(DasarCari):
    def test_cari_menemukan_judul(self):
        self.assertEqual(_id(database.cari(self.conn, "kuis")), [2])

    def test_cari_tidak_peduli_huruf_besar(self):
        self.assertEqual(_id(database.cari(self.conn, "LAPORAN")), [1])

    def test_cari_tidak_ketemu(self):
        self.assertEqual(database.cari(self.conn, "zzz"), [])

    def test_cari_spasi_dirapikan(self):
        self.assertEqual(_id(database.cari(self.conn, "  kuis  ")), [2])

    def test_cari_kata_kosong_mengembalikan_semua(self):
        self.assertEqual(_id(database.cari(self.conn, "")), [1, 2, 3, 4, 5])

    def test_persen_dan_garis_bawah_bukan_wildcard(self):
        self.assertEqual(_id(database.cari(self.conn, "%")), [4])
        self.assertEqual(_id(database.cari(self.conn, "_")), [5])

    def test_aman_dari_sql_injection(self):
        hasil = database.cari(self.conn, "'; DROP TABLE tugas; --")

        self.assertEqual(hasil, [])
        self.assertEqual(len(database.ambil_semua(self.conn)), 5)

    def test_hasil_berbentuk_dict_dengan_boolean(self):
        tugas = database.cari(self.conn, "laporan")[0]

        self.assertIs(tugas["selesai"], True)
        self.assertEqual(tugas["kategori"], "Basis Data")


class TestSaring(DasarCari):
    def test_kategori(self):
        self.assertEqual(_id(database.saring(self.conn, kategori="basis data")), [1])

    def test_prioritas(self):
        self.assertEqual(_id(database.saring(self.conn, prioritas="sedang")), [2, 4, 5])

    def test_status_selesai(self):
        self.assertEqual(_id(database.saring(self.conn, status="selesai")), [1])

    def test_status_belum(self):
        self.assertEqual(_id(database.saring(self.conn, status="belum")), [2, 3, 4, 5])

    def test_gabungan(self):
        hasil = database.saring(
            self.conn, kategori="algoritma", prioritas="sedang", status="belum"
        )

        self.assertEqual(_id(hasil), [2])

    def test_tanpa_syarat_mengembalikan_semua(self):
        self.assertEqual(_id(database.saring(self.conn)), [1, 2, 3, 4, 5])

    def test_status_tidak_dikenal_diabaikan(self):
        self.assertEqual(
            _id(database.saring(self.conn, status="setengah")), [1, 2, 3, 4, 5]
        )


def _referensi_cari(kata):
    """Logika lama (di memori) sebagai pembanding independen."""
    kata = kata.strip().lower()
    return [t for t in tasks.daftar_tugas if kata in t["judul"].lower()]


def _referensi_filter(kategori="", prioritas="", status=""):
    """Logika lama (di memori) sebagai pembanding independen."""
    hasil = []
    for tugas in tasks.daftar_tugas:
        if kategori and tugas["kategori"].lower() != kategori.strip().lower():
            continue
        if prioritas and tugas["prioritas"] != prioritas:
            continue
        if status == "selesai" and not tugas["selesai"]:
            continue
        if status == "belum" and tugas["selesai"]:
            continue
        hasil.append(tugas)
    return hasil


class TestKonsistensiDenganTasks(unittest.TestCase):
    """Hasil SQL harus sama dengan logika lama yang bekerja di memori."""

    def setUp(self):
        siapkan_data_sementara(self)
        tasks.tambah_tugas("Laporan Basis Data", "2026-11-20", "Basis Data", "tinggi")
        tasks.tambah_tugas("Kuis Algoritma", "2026-11-27", "Algoritma", "sedang")
        tasks.tambah_tugas("Presentasi Jaringan", "2026-11-25", "Jaringan", "rendah")
        tasks.tambah_tugas("Kuis Basis Data", "2026-12-01", "Basis Data", "sedang")
        tasks.tandai_selesai(1)
        tasks.tandai_selesai(4)

    def test_cari_sama_dengan_logika_memori(self):
        for kata in ["kuis", "BASIS", "  data ", "zzz", ""]:
            with self.subTest(kata=kata):
                sql = _id(database.cari(tasks.koneksi(), kata))
                self.assertEqual(sql, _id(_referensi_cari(kata)))
                self.assertEqual(_id(tasks.cari_tugas(kata)), _id(_referensi_cari(kata)))

    def test_saring_sama_dengan_logika_memori(self):
        kombinasi = [
            ("", "", ""),
            ("basis data", "", ""),
            ("", "sedang", ""),
            ("", "", "selesai"),
            ("", "", "belum"),
            ("Basis Data", "sedang", "selesai"),
            ("Jaringan", "tinggi", ""),
            ("", "", "setengah"),
        ]
        for kategori, prioritas, status in kombinasi:
            with self.subTest(kategori=kategori, prioritas=prioritas, status=status):
                acuan = _id(_referensi_filter(kategori, prioritas, status))
                sql = _id(database.saring(tasks.koneksi(), kategori, prioritas, status))
                lewat_tasks = _id(tasks.filter_tugas(kategori, prioritas, status))
                self.assertEqual(sql, acuan)
                self.assertEqual(lewat_tasks, acuan)

if __name__ == "__main__":
    unittest.main()