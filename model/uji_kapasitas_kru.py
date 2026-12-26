"""Berapa cepat 45.095 sumur dapat ditutup bila jumlah kru tumbuh bertahap? Keluaran TURUNAN.

Kedatangan pekerjaan memakai bangkitan yang sama dengan monte_carlo_tarif_adaptif.py:
sumur warisan sudah menunggu sejak 2027, sumur gagal standar datang pada 2029, dan sumur hidup lain
datang ketika produksinya mencapai 0,1 bph. Kapasitas = jumlah kru dikali 18,5 sumur per tahun
(Tabel L6.3), kecuali 2027 yang hanya 20 sumur uji coba. Jumlah kru adalah USULAN.

Jalankan: python3 uji_kapasitas_kru.py <folder_output>
"""
import csv, os, sys
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IT, M, Y = 2000, 5000, 30
SC = 45_095 / M
JALUR = {"100 kru tetap sejak 2029": [4, 40, 100], "tumbuh sampai 250 kru pada 2032": [4, 40, 100, 150, 200, 250]}
PER_KRU = 18.5


def datang(q):
    rng = np.random.default_rng(20261214)
    out = np.zeros((IT, Y))
    for i in range(IT):
        mq, s = rng.uniform(.22, .33) * q / .275, rng.uniform(.8, 1.4)
        q0 = rng.lognormal(np.log(mq) - s * s / 2, s, M)
        a = -np.log(1 - rng.uniform(.05, .30, M))
        m = rng.triangular(20.3, 59.6, 198.1)
        rng.lognormal(-.045, .3, M)
        rng.uniform(60, 120)
        ff = rng.uniform(.1, .4)
        leg = q0 <= .1
        te = np.clip(np.where(leg, 1, np.ceil(np.log(np.maximum(q0, .1) / .1) / a)).astype(int), 1, Y)
        fail = (rng.random(M) < ff) & ~leg
        out[i] = np.bincount(np.where(fail, np.minimum(te, 3), te) - 1, minlength=Y) * SC
    return out


baris = []
for q in (.275, .645):
    d = datang(q)
    for nama, kru in JALUR.items():
        kap = np.array([20] + [k * PER_KRU for k in kru[1:]] + [kru[-1] * PER_KRU] * (Y - len(kru)))
        sisa, tutup = np.zeros(IT), np.zeros((IT, Y))
        for t in range(Y):
            sisa += d[:, t]
            tutup[:, t] = np.minimum(sisa, kap[t])
            sisa -= tutup[:, t]
        kum = np.median(np.cumsum(tutup, 1), 0) / 45_095
        for t in (1, 2, 3, 5, 6, 8, 10, 12, 13, 15, 20, 30):
            baris.append([q, nama, 2026 + t, round(float(np.median(tutup[:, t - 1]))), round(float(kum[t - 1]), 3)])
with open(os.path.join(OUT, "kapasitas_kru.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([["rerata_bph", "jalur_kru", "tahun", "sumur_ditutup_P50", "porsi_kumulatif_P50"]] + baris)
for b in baris:
    print(b)
