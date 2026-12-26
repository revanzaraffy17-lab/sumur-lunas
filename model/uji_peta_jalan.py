"""Uji peta jalan pada enam tingkat produksi, termasuk seluruh rentang biaya. Keluaran TURUNAN.

Bangkitan acak dan aturan dana sama dengan uji_masuk_bertahap.py: 126 sumur memungut pada 2027,
semua kabupaten pada 2028, dan antrean gelombang 2029 tiga tahun. Yang ditambahkan:
talangan P90 untuk semua biaya, serta porsi biaya masa depan yang terbayar pungutan
(termasuk sumur yang habis sebelum kabupatennya ikut), tarif tetap 5% dan 8% (data Gambar 2),
sumur sulit yang seluruhnya ditagihkan ke dana (Rp3,3 miliar per sumur, batas atas),
dan sumur beranulus tanpa semen yang biayanya dianggap dua kali lipat. Berkas kedua memuat hasil per kelompok biaya rerata.

Jalankan: python3 uji_peta_jalan.py <folder_output>
"""
import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IT, M, Y, KURS = 2000, 5000, 30, 18_400
SC = 45_095 / M
T = np.arange(1, Y + 1)[None, :]
JADWAL = {"serentak 2027, tanpa antrean": ((1, 1, 1), 1), "peta jalan, antrean tiga tahun": ((126 / 45_095, 1, 1), 3)}
TINGKAT = (.1375, .206, .275, .4435, .645)
SULIT = 3300e6
GANDA = [(.275, "TL", -g) for g in (.1, .3, .5)]    # tanda minus: porsi sumur berbiaya dua kali lipat
KASUS = [(q, "TL", 0) for q in TINGKAT] + [(q, k, 0) for q in (.275, .645) for k in ("T5", "T8")] + [(q, "TL", ps) for q in (.275, .645) for ps in (.005, .01, .03)] + GANDA


def dana(price, prod, close, proj, rem, f, aturan):
    rate, bal, mn, pungut = .08 if aturan == "T8" else .05, 0., 0., 0.
    for t in range(Y):
        bal = bal * 1.04 if bal > 0 else bal
        pungut += rate * price * prod[t]
        bal += rate * price * prod[t] - close[t]
        mn = min(mn, bal)
        if aturan == "TL" and rem[t] > 0:
            x = (bal + rate * price * proj[t]) / rem[t]
            if t < 2:
                need = f * close[t + 1:3].sum()
                if need > 0:
                    x = min(x, (bal + rate * price * prod[t + 1:3].sum()) / need)
            rate = min(.08, rate + .01) if x < 1 else max(.05, rate - .01) if x > 1.2 else rate
    return mn, bal, pungut


def jalan(arg):
    q, aturan, ps = arg
    rk = np.random.default_rng(20261225)
    rng = np.random.default_rng(20261214)
    galat = 1 + .30 * np.clip(np.random.default_rng(20261224).normal(size=IT), -1.9, 1.9)
    biaya = np.zeros(IT)
    h_ = {n: np.zeros((IT, 3)) for n in JADWAL}
    for i in range(IT):
        mq, s = rng.uniform(.22, .33) * q / .275, rng.uniform(.8, 1.4)
        q0 = rng.lognormal(np.log(mq) - s * s / 2, s, M)
        a = -np.log(1 - rng.uniform(.05, .30, M))
        m = rng.triangular(20.3, 59.6, 198.1)
        c = m * rng.lognormal(-.045, .3, M) * 1e6
        icp, ff = rng.uniform(60, 120), rng.uniform(.1, .4)
        if ps > 0:
            c = np.where(rk.random(M) < ps, SULIT, c)
        elif ps < 0:
            c = np.where(rk.random(M) < -ps, 2 * c, c)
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
        close0 = np.bincount(tcf - 1, weights=cf, minlength=Y) * SC
        Rp = cf[fail[h] & (tef >= 3)].sum() * SC
        biaya[i] = m
        for nama, (ik, k) in JADWAL.items():
            p, close, rem = prod.copy(), close0.copy(), rem0.copy()
            close[2] -= Rp
            close[2:2 + k] += Rp / k
            for j in range(k - 1):
                rem[2 + j] += Rp * (k - 1 - j) / k
            p[:3] *= ik
            close[:3] *= ik
            mn, bal, pungut = dana(icp * KURS, p, close, proj, rem, galat[i], aturan)
            h_[nama][i] = mn, bal, min(1, pungut / close0.sum())
    ok = biaya <= 60
    r = lambda x, n=3: round(float(x), n)
    kel = [[q, aturan, ps, n, b, r((biaya > lo).mean() - (biaya > hi).mean()), r((d[(biaya > lo) & (biaya <= hi), 0] >= 0).mean()),
            r(np.median(d[(biaya > lo) & (biaya <= hi), 2])), r(max(0, np.percentile(-d[(biaya > lo) & (biaya <= hi), 0], 90)) / 1e12, 2), "turunan"]
           for n, d in h_.items() for b, lo, hi in (("<=60", 0, 60), ("60-90", 60, 90), (">90", 90, 999))]
    return kel, [[q, aturan, ps, n, r((d[:, 0] >= 0).mean()), r((d[ok, 0] >= 0).mean()),
             r(max(0, np.percentile(-d[:, 0], 90)) / 1e12, 2), r(max(0, np.percentile(-d[ok, 0], 90)) / 1e12, 2),
             r(max(0, np.percentile(-d[:, 0], 50)) / 1e12, 2),
             r(np.median(d[:, 2])), r(np.percentile(d[:, 2], 10)), r(np.median(d[ok, 2])), "turunan"] for n, d in h_.items()]


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        semua = list(ex.map(jalan, KASUS))
    hasil = [b for _, x in semua for b in x]
    kelompok = [b for k, x in semua if x[0][2] == 0 for b in k]
    kepala = ["rerata_bph", "aturan_tarif", "porsi_sumur_sulit", "jadwal", "tanpa_defisit_semua", "tanpa_defisit_le60", "talangan_P90_semua_rp_T",
              "talangan_P90_le60_rp_T", "talangan_P50_semua_rp_T", "porsi_terbayar_P50", "porsi_terbayar_P10", "porsi_terbayar_le60_P50", "label"]
    with open(os.path.join(OUT, "peta_jalan_produksi.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([kepala] + hasil)
    for b in hasil:
        print(b)
    with open(os.path.join(OUT, "peta_jalan_kelompok_biaya.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["rerata_bph", "aturan_tarif", "porsi_sumur_sulit", "jadwal", "biaya_rerata_rp_juta", "porsi_iterasi",
                                  "tanpa_defisit", "porsi_terbayar_P50", "talangan_P90_rp_T", "label"]] + kelompok)
    for b in kelompok:
        print(b)
