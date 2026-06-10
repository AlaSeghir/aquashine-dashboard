"""Quotation number generation + per-deal folder creation.

Format: T-{INITIALS}{YY}{seq}
    T   = literal prefix (Teklif)
    INITIALS = salesperson initials (e.g. FS for Furkan Sönmez)
    YY  = current year, last 2 digits (e.g. 26 for 2026)
    seq = sequential number, auto-detected from existing folders + 1

Source of truth for `seq` is the BASE_DEALS_FOLDER. The function lists
all subfolders matching the exact pattern for the current year +
salesperson and picks max(seq)+1. New year → no matching folders →
sequence naturally resets to 1.
"""
import re
from datetime import datetime
from pathlib import Path

from sqlalchemy import text

from src.config import BASE_DEALS_FOLDER
from src.database import get_engine


def initials_for(salesperson: str) -> str:
    """'Furkan Sönmez' -> 'FS', 'Gülay Kaya' -> 'GK'."""
    parts = salesperson.strip().split()
    return "".join(p[0].upper() for p in parts if p)


def salesperson_dir(salesperson: str, base: Path = None) -> Path:
    """Return (and create) the salesperson's own subfolder inside `base`."""
    base = base or BASE_DEALS_FOLDER
    p = base / salesperson
    p.mkdir(parents=True, exist_ok=True)
    return p


def _scan_max_seq_fs(initials: str, yy: str, sp_dir: Path) -> int:
    """Scan the salesperson's folder for T-{initials}{yy}NN subfolders."""
    pattern = re.compile(rf"^T-{re.escape(initials)}{yy}(\d+)$")
    max_seq = 0
    for child in sp_dir.iterdir():
        if not child.is_dir():
            continue
        m = pattern.match(child.name)
        if m:
            max_seq = max(max_seq, int(m.group(1)))
    return max_seq


def _scan_max_seq_db(initials: str, yy: str) -> int:
    """Scan the deals table for the max sequence already taken for this
    salesperson + year. Protects against FS/DB drift."""
    pattern = re.compile(rf"^T-{re.escape(initials)}{yy}(\d+)$")
    prefix = f"T-{initials}{yy}"
    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT quotation_number FROM deals "
            "WHERE quotation_number LIKE :p"
        ), {"p": f"{prefix}%"}).fetchall()
    max_seq = 0
    for (q,) in rows:
        if not q:
            continue
        m = pattern.match(q)
        if m:
            max_seq = max(max_seq, int(m.group(1)))
    return max_seq


def next_quotation_number(salesperson: str, base: Path = None) -> str:
    """Compute the next quotation number for the given salesperson by
    taking the max of (folders on disk) and (existing DB rows). Always
    reads both fresh on every call."""
    base = base or BASE_DEALS_FOLDER
    initials = initials_for(salesperson)
    yy = datetime.now().strftime("%y")
    sp_dir = salesperson_dir(salesperson, base)
    fs_max = _scan_max_seq_fs(initials, yy, sp_dir)
    db_max = _scan_max_seq_db(initials, yy)
    seq = max(fs_max, db_max) + 1
    return f"T-{initials}{yy}{seq}"


def create_deal_folder(salesperson: str, base: Path = None, max_retries: int = 5):
    """Compute next quotation number AND atomically create its folder
    inside the salesperson's own subfolder.

    Retries on FileExistsError in case two saves race to the same number.
    Returns (quotation_number, folder_path).
    """
    base = base or BASE_DEALS_FOLDER
    sp_dir = salesperson_dir(salesperson, base)
    for _ in range(max_retries):
        qnum = next_quotation_number(salesperson, base)
        folder = sp_dir / qnum
        try:
            folder.mkdir(parents=True, exist_ok=False)
            return qnum, folder
        except FileExistsError:
            # Race: another save took this number. Recompute and retry.
            continue
    raise RuntimeError(
        f"Could not create a unique quotation folder for {salesperson} "
        f"after {max_retries} retries."
    )
