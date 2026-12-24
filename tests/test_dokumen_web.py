import re
import unittest
from pathlib import Path

from src.api import PESAN_GALAT, PESAN_SUKSES, create_app

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
POLA_JUDUL = re.compile(r"^## (GET|POST|PUT|DELETE) (\S+)\s*$", re.MULTILINE)
METODE_DIABAIKAN = {"HEAD", "OPTIONS"}


def _route_aplikasi():
    """Kumpulan (method, path) milik aplikasi, <int:id_tugas> ditulis {id}."""
    hasil = set()
    for rule in create_app().url_map.iter_rules():
        if rule.endpoint == "static":
            continue
        path = re.sub(r"<[^>]+>", "{id}", rule.rule)
        for metode in rule.methods - METODE_DIABAIKAN:
            hasil.add((metode, path))
    return hasil


def _baca(nama):
    return (FOLDER_PROYEK / nama).read_text(encoding="utf-8")


def _route_dokumen(nama):
    return set(POLA_JUDUL.findall(_baca(nama)))


class TestRouteTerdokumentasi(unittest.TestCase):
    def setUp(self):
        semua = _route_aplikasi()
        self.route_api = {r for r in semua if r[1].startswith("/tugas")}
        self.route_web = semua - self.route_api

    def test_daftar_route_tidak_kosong(self):
        # Penjaga: kalau pembacaan route gagal, test lain tidak lulus diam-diam
        self.assertIn(("GET", "/"), self.route_web)
        self.assertIn(("POST", "/tambah"), self.route_web)
        self.assertIn(("GET", "/tugas"), self.route_api)
        self.assertIn(("DELETE", "/tugas/{id}"), self.route_api)

    def test_route_web_sama_dengan_docs_web(self):
        self.assertEqual(self.route_web, _route_dokumen("docs/web.md"))

    def test_route_api_sama_dengan_docs_api(self):
        self.assertEqual(self.route_api, _route_dokumen("docs/api.md"))

    def test_route_static_tidak_dihitung(self):
        semua = self.route_web | self.route_api
        self.assertFalse([r for r in semua if r[1].startswith("/static")])


class TestIsiDokumenWeb(unittest.TestCase):
    def test_semua_kode_pesan_terdokumentasi(self):
        isi = _baca("docs/web.md")
        kode_semua = set(PESAN_SUKSES) | set(PESAN_GALAT)

        for kode in sorted(kode_semua):
            with self.subTest(kode=kode):
                self.assertIn(f"`{kode}`", isi)

    def test_semua_pesan_sama_dengan_teks_di_aplikasi(self):
        isi = _baca("docs/web.md")

        for pesan in list(PESAN_SUKSES.values()) + list(PESAN_GALAT.values()):
            with self.subTest(pesan=pesan):
                self.assertIn(pesan, isi)

    def test_readme_menaut_dokumen_web(self):
        self.assertIn("docs/web.md", _baca("README.md"))


if __name__ == "__main__":
    unittest.main()