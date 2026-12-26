"""Uji kabupaten masuk bertahap, kedalaman sumur, dan jadwal penutupan. Keluaran TURUNAN.

Bangkitan identik dengan monte_carlo_tarif_adaptif.py. Tiga pertanyaan:
1. Bila pungutan baru berlaku penuh pada 2029 (bukan serentak pada 2027), apakah dana masih cukup?
   Dana hanya menanggung sumur yang sudah ikut. Sumur hidup yang habis sebelum kabupatennya ikut
   menjadi beban publik dan dilaporkan terpisah (kolom publik). Gelombang 2029 ditanggung penuh.
2. Berapa sumur yang ditutup setiap tahun, termasuk sumur warisan yang dibagi rata sepuluh tahun?
3. Apa yang terjadi bila biaya setiap sumur naik karena sumur lebih dalam?

Jalankan: python3 uji_masuk_bertahap.py <folder_output>
"""
import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IT, M, Y, KURS = 2000, 5000, 30, 18_400
SC = 45_095 / M
T = np.arange(1, Y + 1)[None, :]
# porsi produksi yang sudah dipungut pada 2027, 2028, 2029
IKUT = {"serentak 2027": (1, 1, 1), "separuh 2027, penuh 2028": (.5, 1, 1),
        "126 sumur 2027, penuh 2028": (126 / 45_095, 1, 1),
        "126 sumur 2027, separuh 2028, penuh 2029": (126 / 45_095, .5, 1)}
ANTRE = (1, 3, 5)


def dana(price, prod, close, proj, rem, f, ikut):
    p = prod.copy()
    p[:3] *= ikut
    close = close.copy()
    close[:3] *= ikut
    rate, bal, mn = .05, 0., 0.
    for t in range(Y):
        bal = bal * 1.04 if bal > 0 else bal
        bal += rate * price * p[t] - close[t]
        mn = min(mn, bal)
        if rem[t] > 0:
            x = (bal + rate * price * proj[t]) / rem[t]
            if t < 2:
                need = f * close[t + 1:3].sum()
                if need > 0:
                    x = min(x, (bal + rate * price * p[t + 1:3].sum()) / need)
            rate = min(.08, rate + .01) if x < 1 else max(.05, rate - .01) if x > 1.2 else rate
    return mn, bal


def jalan(arg):
    q, tambah = arg
    rng = np.random.default_rng(20261214)
    galat = 1 + .30 * np.clip(np.random.default_rng(20261224).normal(size=IT), -1.9, 1.9)
    biaya, tutup, waris = np.zeros(IT), np.zeros((IT, Y)), np.zeros(IT)
    h_ = {(a, k): np.zeros((IT, 3)) for a in IKUT for k in ANTRE}
    for i in range(IT):
        mq, s = rng.uniform(.22, .33) * q / .275, rng.uniform(.8, 1.4)
        q0 = rng.lognormal(np.log(mq) - s * s / 2, s, M)
        a = -np.log(1 - rng.uniform(.05, .30, M))
        m = rng.triangular(20.3, 59.6, 198.1) + tambah
        c = m * rng.lognormal(-.045, .3, M) * 1e6
        icp, ff = rng.uniform(60, 120), rng.uniform(.1, .4)
        leg = q0 <= .1
        te = np.clip(np.where(leg, 1, np.ceil(np.log(np.maximum(q0, .1) / .1) / a)).astype(int), 1, Y)
        fail = (rng.random(M) < ff) & ~leg
        tc = np.where(fail, np.minimum(te, 3), te)
        h = ~leg
        af, tcf, tef, cf = a[h][:, None], tc[h], te[h], c[h]
        pf = 365 * q0[h][:, None] * (np.exp(-af * (T - 1)) - np.exp(-af * T)) / af
        prod = np.where(T <= tcf[:, None], pf, 0).sum(0) * SC
        cum = np.cumsum(np.where(T <= tef[:, None], pf, 0), 1)
        al = tcf[:, None] > T
        proj = ((cum[:, -1:] - cum) * al).sum(0) * SC
        rem0 = (cf[:, None] * al).sum(0) * SC
        paksa = fail[h] & (tef >= 3)
        close0 = np.bincount(tcf - 1, weights=cf, minlength=Y) * SC
        Rp, np_ = cf[paksa].sum() * SC, paksa.sum() * SC
        biaya[i], waris[i] = m, leg.sum() * SC
        n = np.bincount(tcf - 1, minlength=Y) * SC
        n[2] -= np_
        n[2:5] += np_ / 3
        n[:10] += waris[i] / 10
        tutup[i] = n
        for k in ANTRE:
            close, rem = close0.copy(), rem0.copy()
            close[2] -= Rp
            close[2:2 + k] += Rp / k
            for j in range(k - 1):
                rem[2 + j] += Rp * (k - 1 - j) / k
            for nama, ik in IKUT.items():
                publik = (close[:3] * (1 - np.array(ik))).sum()
                h_[nama, k][i] = *dana(icp * KURS, prod, close, proj, rem, galat[i], ik), publik
    ok = biaya <= 60
    baris = [["dana", q, tambah, nama, k, round(float((d[:, 0] >= 0).mean()), 3),
              round(float((d[ok, 0] >= 0).mean()), 3) if ok.any() else "",
              round(max(0., float(np.percentile(-d[ok, 0], 90))) / 1e12, 2) if ok.any() else "",
              round(float((d[ok, 1] >= 0).mean()), 3) if ok.any() else "",
              round(float(ok.mean()), 3), round(float(np.median(d[:, 2])) / 1e12, 2)] for (nama, k), d in h_.items()]
    md = np.median(tutup, 0)
    kum = np.median(np.cumsum(tutup, 1), 0) / 45_095
    jad = [["jadwal", q, tambah, f"tahun {t}", "", round(float(md[t - 1])), round(float(kum[t - 1]), 3), "", "", "", ""]
           for t in (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30)] if tambah == 0 else []
    if tambah == 0:
        jad.append(["jadwal", q, 0, "rerata 2027-2036", "", round(float(np.median(tutup[:, :10].mean(1)))), "", "", "", "", ""])
    return baris + jad


if __name__ == "__main__":
    kasus = [(.275, 0), (.645, 0), (.275, 6.8), (.275, 11.3)]    # tambahan Rp juta per sumur: 300 m dan 400 m
    with ProcessPoolExecutor(4) as ex:
        hasil = [b for r in ex.map(jalan, kasus) for b in r]
    kepala = ["jenis", "rerata_bph", "tambahan_biaya_rp_juta", "skenario", "antrean_tahun", "peluang_semua_atau_sumur_ditutup",
              "peluang_le60_atau_porsi_kumulatif", "talangan_P90_le60_rp_T", "saldo_akhir_nonneg_le60", "porsi_iterasi_le60", "beban_publik_sebelum_ikut_P50_rp_T"]
    with open(os.path.join(OUT, "masuk_bertahap.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([kepala] + hasil)
    for b in hasil:
        print(b)
