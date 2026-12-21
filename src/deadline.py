"""Penanda deadline untuk tampilan: terlambat atau segera."""

from datetime import date, datetime

# Tugas yang jatuh tempo dalam sekian hari ke depan (termasuk hari ini) dianggap "segera"
AMBANG_SEGERA = 3

LABEL_PENANDA = {"terlambat": "Terlambat", "segera": "Segera"}


def status_deadline(deadline, selesai, hari_ini=None):
    """Kembalikan "terlambat", "segera", atau "" (tidak ada penanda).

    deadline : teks YYYY-MM-DD
    selesai  : tugas yang sudah selesai tidak pernah diberi penanda
    hari_ini : objek date; kosong = tanggal hari ini di komputer
    """
    if selesai:
        return ""
    if hari_ini is None:
        hari_ini = date.today()
    try:
        tanggal = datetime.strptime(deadline, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return ""

    selisih = (tanggal - hari_ini).days
    if selisih < 0:
        return "terlambat"
    if selisih <= AMBANG_SEGERA:
        return "segera"
    return ""