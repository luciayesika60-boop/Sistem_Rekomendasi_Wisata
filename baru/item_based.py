import numpy as np
import pandas as pd

from data_wisata import baca_data

K = 5


def cosine_similarity(df_matrix, i, j):
    i_j = df_matrix[[i, j]].dropna()
    if i_j.empty:
        return 0.0
    a = i_j[i].values
    b = i_j[j].values
    panjang_a = np.sqrt(np.sum(a ** 2))
    panjang_b = np.sqrt(np.sum(b ** 2))
    if panjang_a == 0 or panjang_b == 0:
        return 0.0
    return np.sum(a * b) / (panjang_a * panjang_b)


def hitung(user, tempat_suka):
    _, df_matrix = baca_data()
    place = df_matrix.columns
    user_ada = user in df_matrix.index
    hasil_rating = {}

    for t in tempat_suka:
        sim_t = pd.Series({j: cosine_similarity(df_matrix, t, j) for j in place if j != t})
        top5 = sim_t.sort_values(ascending=False).head(K)

        if user_ada:
            rating_user = df_matrix.loc[user, top5.index]
        else:
            rating_user = pd.Series(np.nan, index=top5.index)

        valid = rating_user.fillna(df_matrix[top5.index].mean()).dropna()
        sim_valid = top5[valid.index]
        if sim_valid.sum() != 0:
            hasil_rating[t] = (sim_valid * valid).sum() / sim_valid.sum()

    df_matrix_baru = df_matrix.copy()
    if not user_ada:
        df_matrix_baru.loc[user] = np.nan
    for t, r in hasil_rating.items():
        if pd.isna(df_matrix_baru.loc[user, t]):   # rating asli tidak ditimpa
            df_matrix_baru.loc[user, t] = r

    return df_matrix_baru, hasil_rating