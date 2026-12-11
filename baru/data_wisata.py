"""Akses data: path, rating, info wisata."""
import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

# Folder dataset: sejajar dengan folder kode ini
FOLDER     = Path(__file__).resolve().parent.parent / "Dataset Wisata Magelang"
CSV_INFO   = FOLDER / "Dataset_tourisMagelang.csv"
CSV_RATING = FOLDER / "Dataset_Rating_Mgl.csv"
GAMBAR_DIR = FOLDER / "Image Wisata"


def cek_file():
    """Validasi file/folder sebelum program berjalan (dipanggil dari gui)."""
    for p in (CSV_INFO, CSV_RATING, GAMBAR_DIR):
        assert p.exists(), f"Tidak ditemukan: {p}"


@lru_cache(maxsize=1)
def baca_data():
    """Hasil: (tabel rating mentah, matrix user x tempat)."""
    rating = pd.read_csv(CSV_RATING)
    matrix = rating.pivot_table(index="User_Id", columns="Place_Name", values="Place_Rating")
    return rating, matrix


def baca_info():
    return pd.read_csv(CSV_INFO)


def ambil_kota(alamat):
    if not isinstance(alamat, str):
        return "-"
    m = re.search(r"(Kota Magelang|Kabupaten Magelang)", alamat)
    if m:
        return m.group(1)
    bagian = [b.strip() for b in alamat.split(",") if b.strip()]
    return bagian[-2] if len(bagian) >= 2 else "-"


def format_rupiah(harga):
    try:
        h = float(harga)
        if pd.isna(h) or h == 0:
            return "Gratis"
        return "Rp" + f"{int(h):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "-"


def bangun_data_wisata(frame=None):
    """Daftar dict wisata untuk ditampilkan di GUI."""
    if frame is None:
        frame = baca_info()
    hasil = []
    for _, row in frame.iterrows():
        hw = row.get("Weekday_Price", 0)
        he = row.get("Weekend_Holiday_Price", 0)
        harga_acuan = hw if (hw and not pd.isna(hw)) else he
        try:
            rating = float(row.get("Rating_Gmaps", 0))
        except (TypeError, ValueError):
            rating = 0.0
        hasil.append({
            "id":            str(row.get("Place_Id", "-")),
            "nama":          str(row.get("Place_Name", "")).strip(),
            "lokasi":        ambil_kota(row.get("Address", "")),
            "kategori":      str(row.get("Category", "")).strip(),
            "deskripsi":     str(row.get("Description", "")).strip(),
            "harga":         format_rupiah(harga_acuan),
            "harga_weekday": format_rupiah(hw),
            "harga_weekend": format_rupiah(he),
            "rating":        rating,
            "alamat":        str(row.get("Address", "")).strip(),
        })
    return hasil