"""Pengaturan aplikasi dari environment variable."""

import os
import re
from pathlib import Path

from src.database import FILE_DB

PORT_BAWAAN = 5000


def ambil_port(env=None):
    """Baca TASKS_PORT. Kosong atau tidak ada = 5000.

    Melempar ValueError kalau bukan angka 1-65535.
    """
    env = os.environ if env is None else env
    teks = env.get("TASKS_PORT", "").strip()
    if not teks:
        return PORT_BAWAAN
    if not re.fullmatch(r"[0-9]+", teks) or not 1 <= int(teks) <= 65535:
        raise ValueError("TASKS_PORT harus berupa angka 1-65535.")
    return int(teks)


def ambil_path_db(env=None):
    """Baca TASKS_DB. Kosong atau tidak ada = data/tasks.db di folder proyek."""
    env = os.environ if env is None else env
    teks = env.get("TASKS_DB", "").strip()
    return Path(teks) if teks else FILE_DB

def ambil_password(env=None):
    """Baca TASKS_PASSWORD. Kosong atau tidak ada = login dimatikan ("")."""
    env = os.environ if env is None else env
    teks = env.get("TASKS_PASSWORD", "")
    return teks if teks.strip() else ""


def ambil_secret(env=None):
    """Baca TASKS_SECRET (kunci tanda tangan cookie sesi). Kosong = ""."""
    env = os.environ if env is None else env
    return env.get("TASKS_SECRET", "").strip()