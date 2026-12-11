import pandas as pd

import item_based
import user_based


def rekomendasi(user, tempat_suka, jumlah=5):
    """Item-based dulu (mengisi rating tempat favorit), lalu user-based."""
    matrix, _ = item_based.hitung(user, tempat_suka)
    target = matrix.columns[matrix.loc[user].isna()]
    sims = user_based.hitung_sim(matrix, user)
    pred = pd.Series({t: user_based.prediksi(matrix, user, t, sims=sims) for t in target}, dtype=float)
    return pred.dropna().sort_values(ascending=False).head(jumlah)