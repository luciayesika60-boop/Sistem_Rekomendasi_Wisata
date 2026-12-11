import numpy as np
import pandas as pd

# KODE ASLI kamu, tidak diubah:
#   item_based.py = versi baru dari GitHub (input user + 2 tempat yang disukai,
#                   hasilnya df_matrix_baru, hasil_rating, tempat_suka)
#   user_based.py = kode user-based (Userbase_sim, prediksi, isi_prediksi)
import item_based   # saat di-import: meminta input, menjalankan item-based, mencetak barisnya
import user_based   # saat di-import: hanya memuat fungsi (blok __main__ tidak jalan)

K = 5

pd.set_option("display.max_rows", None)
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

# ---------- hasil tahap 1 (item-based) ----------
user = item_based.user
matrix = item_based.df_matrix_baru.copy()         # baris user sudah berisi rating hasil item-based
tempat_suka = item_based.tempat_suka              # 2 tempat yang dipilih user
hasil_item = item_based.hasil_rating              # {tempat: rating hasil item-based}

sudah_terisi = matrix.loc[user].dropna().index    # tempat yang sudah punya rating (asli / item-based)

# ---------- tahap 2 (user-based) ----------
# Prediksi semua tempat lain yang belum punya rating untuk user ini.
target = [t for t in matrix.columns if t not in sudah_terisi]

pred_user = {}
for t in target:
    pred_user[t] = user_based.prediksi(matrix, user, t, k=K)

# ---------- hasil ----------
tabel = pd.Series(pred_user, name="Prediksi_User_Based").sort_values(ascending=False)
tabel_bulat = tabel.round().astype(int).to_frame("Prediksi_Rating")

print("\n=== Hasil item-based (tempat yang kamu suka) ===")
print(pd.Series(hasil_item).round().astype(int).to_frame("Rating"))

print("\n=== Top 5 rekomendasi (item-based -> user-based) ===")
print(tabel_bulat.head(5))

print("\n=== Semua tempat hasil user-based ===")
print(tabel_bulat)

# Baris user yang sudah terisi penuh: hasil item-based + hasil user-based
baris_akhir = matrix.loc[user].copy()
baris_akhir[tabel.index] = tabel
print(f"\n=== Rating user {user} setelah diisi ===")
print(baris_akhir.dropna().round().astype(int).to_frame("Rating"))
