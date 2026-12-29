"""Pintu masuk untuk server produksi (gunicorn)."""

import os

from src import konfigurasi, logger, tasks
from src.api import create_app


def buat_aplikasi(env=None, aktifkan_log=True):
    """Siapkan database dan kembalikan aplikasi Flask untuk produksi.

    Melempar RuntimeError kalau TASKS_PASSWORD atau TASKS_SECRET kosong,
    supaya aplikasi tidak pernah terbuka tanpa login di internet.
    """
    env = os.environ if env is None else env
    password = konfigurasi.ambil_password(env)
    secret = konfigurasi.ambil_secret(env)

    if not password:
        raise RuntimeError("TASKS_PASSWORD wajib diisi untuk menjalankan server produksi.")
    if not secret:
        raise RuntimeError("TASKS_SECRET wajib diisi untuk menjalankan server produksi.")

    if aktifkan_log:
        logger.aktifkan()
    tasks.mulai()
    return create_app(password=password, secret=secret)