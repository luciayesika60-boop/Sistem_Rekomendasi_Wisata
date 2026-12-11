import numpy as np
import pandas as pd

from data_wisata import baca_data


def Userbase_sim(matrix, u, i):
    user_rating = matrix.loc[[u, i]].dropna(axis=1)
    if user_rating.shape[1] < 2:
        return 0.0
    a, b = user_rating.loc[u], user_rating.loc[i]
    a = a - matrix.loc[u].mean()
    b = b - matrix.loc[i].mean()
    atas = (a * b).sum()
    bawah = np.sqrt((a * a).sum()) * np.sqrt((b * b).sum())
    if bawah == 0:
        return 0.0
    return atas / bawah


def hitung_sim(matrix, x):
    """Similarity user x terhadap semua user lain (dihitung sekali, dipakai ulang)."""
    return {v: Userbase_sim(matrix, x, v) for v in matrix.index if v != x}


def prediksi(matrix, x, tempat, k=5, sims=None):
    """sims (opsional): hasil hitung_sim(), supaya tidak dihitung ulang tiap tempat."""
    mean_u = matrix.loc[x].mean()
    kandidat = []
    for v in matrix.index:
        if v == x or pd.isna(matrix.loc[v, tempat]):
            continue
        mirip = sims[v] if sims is not None else Userbase_sim(matrix, x, v)
        if mirip > 0:
            selisih = matrix.loc[v, tempat] - matrix.loc[v].mean()
            kandidat.append((mirip, selisih))
    kandidat = sorted(kandidat, key=lambda p: p[0], reverse=True)[:k]
    pembagi = sum(abs(mirip) for mirip, _ in kandidat)
    if pembagi == 0:
        return mean_u
    pred = mean_u + sum(mirip * d for mirip, d in kandidat) / pembagi
    return min(max(pred, 1), 5)


def isi_prediksi(matrix, k=5):
    akhir = matrix.copy()
    for x in matrix.index:
        for tempat in matrix.columns[matrix.loc[x].isna()]:
            akhir.loc[x, tempat] = prediksi(matrix, x, tempat, k)
    return akhir


if __name__ == "__main__":
    _, matrix = baca_data()
    print(isi_prediksi(matrix).iloc[:10, :5].round().astype("Int64"))