"""Pembatas percobaan login: kunci sementara setelah terlalu banyak salah."""

import time


class PembatasLogin:
    """Kunci sebuah alamat setelah `maks_gagal` kali salah berturut-turut.

    - Kunci berlangsung `kunci_detik` detik.
    - Kegagalan yang sudah lebih lama dari `kunci_detik` tidak dihitung lagi.
    - Login berhasil menghapus hitungan.
    - Data hanya di memori: hilang saat server dimulai ulang.
    - waktu: fungsi pengembali detik (bisa diganti di test).
    """

    def __init__(self, maks_gagal=5, kunci_detik=300, waktu=time.monotonic):
        if maks_gagal < 1 or kunci_detik <= 0:
            raise ValueError("maks_gagal harus >= 1 dan kunci_detik harus > 0.")
        self.maks_gagal = maks_gagal
        self.kunci_detik = kunci_detik
        self._waktu = waktu
        self._gagal = {}   # kunci -> (jumlah gagal, waktu gagal terakhir)
        self._sampai = {}  # kunci -> waktu kunci berakhir

    def sisa_kunci(self, kunci):
        """Sisa detik kunci, atau 0 kalau tidak terkunci."""
        sampai = self._sampai.get(kunci)
        if sampai is None:
            return 0
        sisa = sampai - self._waktu()
        if sisa <= 0:
            del self._sampai[kunci]
            self._gagal.pop(kunci, None)
            return 0
        return sisa

    def catat_gagal(self, kunci):
        """Catat satu kegagalan; kunci alamat kalau sudah mencapai batas."""
        self._bersihkan()
        sekarang = self._waktu()
        jumlah = self._gagal.get(kunci, (0, 0))[0] + 1
        self._gagal[kunci] = (jumlah, sekarang)
        if jumlah >= self.maks_gagal:
            self._sampai[kunci] = sekarang + self.kunci_detik

    def reset(self, kunci):
        """Hapus hitungan dan kunci (dipanggil saat login berhasil)."""
        self._gagal.pop(kunci, None)
        self._sampai.pop(kunci, None)

    def _bersihkan(self):
        """Buang data kedaluwarsa supaya memori tidak membengkak."""
        sekarang = self._waktu()
        for kunci, sampai in list(self._sampai.items()):
            if sampai <= sekarang:
                del self._sampai[kunci]
                self._gagal.pop(kunci, None)
        for kunci, (_, terakhir) in list(self._gagal.items()):
            if kunci not in self._sampai and sekarang - terakhir > self.kunci_detik:
                del self._gagal[kunci]