"""Uji antrean penutupan 2029 (Lampiran 9). Keluaran TURUNAN.

Bangkitan identik dengan monte_carlo_tarif_adaptif.py. Dua pertanyaan:
1. Berapa sumur gagal standar yang harus berhenti pada akhir 2029, dan berapa kru
   (18,5 sumur per kru per tahun, Tabel L6.3) yang dibutuhkan untuk menutupnya?
2. Bila sumur itu berhenti berproduksi pada 2029 tetapi penyumbatannya diantrekan
   selama K tahun (2029, 2030, ...), apakah Dana Pascasumur tetap aman?

Jalankan: python3 uji_antrean_2029.py <folder_output> [rerata_bph]
Tanpa rerata_bph dipakai skenario rendah 0,275; 0.645 = skenario Musi Banyuasin 2022.
"""
import csv, os, sys
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
Q = float(sys.argv[2]) if len(sys.argv) > 2 else .275
AKHIR = "" if Q == .275 else f"_{Q:g}bph".replace(".", "")
rng = np.random.default_rng(20261214)
IT, M, Y, KURS = 2000, 5000, 30, 18_400
SC = 45_095 / M
galat = 1 + 0.30 * np.clip(np.random.default_rng(20261224).normal(size=IT), -1.9, 1.9)
KRU = 18.5
LAMA = (1, 2, 3, 5)
T = np.arange(1, Y + 1)[None, :]


def dana(price, prod, close, proj, rem, f):
    rate, bal, mn = 0.05, 0.0, 0.0
    for t in range(Y):
        bal = bal * 1.04 if bal > 0 else bal
        bal += rate * price * prod[t] - close[t]
        mn = min(mn, bal)
        if rem[t] > 0:
            x = (bal + rate * price * proj[t]) / rem[t]
            if t < 2:
                need = f * close[t + 1:3].sum()
                if need > 0:
                    x = min(x, (bal + rate * price * prod[t + 1:3].sum()) / need)
            rate = min(.08, rate + .01) if x < 1 else max(.05, rate - .01) if x > 1.2 else rate
    return mn


biaya, gagal, hasil = np.zeros(IT), np.zeros(IT), {k: np.zeros(IT) for k in LAMA}
for i in range(IT):
    mq, s = rng.uniform(.22, .33) * Q / .275, rng.uniform(.8, 1.4)
    q0 = rng.lognormal(np.log(mq) - s * s / 2, s, M)
    a = -np.log(1 - rng.uniform(.05, .30, M))
    m = rng.triangular(20.3, 59.6, 198.1)
    c = m * rng.lognormal(-.045, .3, M) * 1e6
    icp, ff = rng.uniform(60, 120), rng.uniform(.1, .4)
    leg = q0 <= .1
    te = np.clip(np.where(leg, 1, np.ceil(np.log(np.maximum(q0, .1) / .1) / a)).astype(int), 1, Y)
    fail = (rng.random(M) < ff) & ~leg
    tc = np.where(fail, np.minimum(te, 3), te)
    h = ~leg
    q, af, tcf, tef, cf = q0[h], a[h][:, None], tc[h], te[h], c[h]
    pf = 365 * q[:, None] * (np.exp(-af * (T - 1)) - np.exp(-af * T)) / af
    prod = np.where(T <= tcf[:, None], pf, 0).sum(0) * SC
    cum = np.cumsum(np.where(T <= tef[:, None], pf, 0), 1)
    al = tcf[:, None] > T
    proj = ((cum[:, -1:] - cum) * al).sum(0) * SC
    rem0 = (cf[:, None] * al).sum(0) * SC
    paksa = fail[h] & (tef >= 3)
    close0 = np.bincount(tcf - 1, weights=cf, minlength=Y) * SC
    Rp = cf[paksa].sum() * SC
    biaya[i], gagal[i] = m, paksa.sum() * SC
    for k in LAMA:
        close, rem = close0.copy(), rem0.copy()
        close[2] -= Rp
        close[2:2 + k] += Rp / k
        for j in range(k - 1):                       # sumur antre tetap menjadi sisa biaya tutup
            rem[2 + j] += Rp * (k - 1 - j) / k
        hasil[k][i] = dana(icp * KURS, prod, close, proj, rem, galat[i])

ok = biaya <= 60
g = np.percentile(gagal, [10, 50, 90])
rows = [["lama_antrean_tahun", "sumur_per_tahun_P50", "kru_per_tahun_P10", "kru_per_tahun_P50", "kru_per_tahun_P90",
         "peluang_tanpa_defisit_biaya_le_60jt", "talangan_maks_P90_rp_T", "label"]]
for k in LAMA:
    d = hasil[k][ok]
    rows.append([k, round(g[1] / k), *[round(x / k / KRU) for x in g], round(float((d >= 0).mean()), 3),
                 round(float(max(0, np.percentile(-d, 90) / 1e12)), 2), "turunan"])
with open(os.path.join(OUT, f"antrean_2029{AKHIR}.csv"), "w", newline="") as f:
    csv.writer(f).writerows(rows)
print("sumur gagal standar P10/P50/P90", g.round())
for r in rows: print(r)
