"""Dua uji tambahan untuk Tangga Lunas. Keluaran TURUNAN.

1. Dana per kabupaten. Simulasi dasar memakai satu sebaran produksi nasional. Di sini 45.095 sumur dibagi
   ke Musi Banyuasin (22.381 sumur) dan sembilan kabupaten lain yang ukurannya dianggap sama, lalu setiap
   kabupaten diberi pengali produksi lognormal (sebaran logaritmik 0 / 0,25 / 0,5) yang rerata tertimbangnya
   dinormalkan ke 1. Setiap kabupaten mengelola dana dan tarifnya sendiri.
2. Sumur sulit. Sebagian sumur hidup diganti biayanya menjadi Rp3,3 miliar, yaitu taksiran biaya darurat
   satu semburan di Batanghari (batas atas), dan seluruhnya ditagihkan ke dana.

Jalankan: python3 uji_kabupaten_dan_sumur_sulit.py <folder_output>
"""
import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IT, M, Y, KURS = 2000, 5000, 30, 18_400
SC = 45_095 / M
T = np.arange(1, Y + 1)[None, :]
MUBA = round(M * 22_381 / 45_095)
LAIN = 9
KAB = np.r_[np.zeros(MUBA, int), 1 + np.arange(M - MUBA) % LAIN]
SULIT = 3300e6


def dana(price, prod, close, proj, rem, f):
    rate, bal, mn = .05, 0., 0.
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


def jalan(arg):
    q, sk, ps = arg
    rng = np.random.default_rng(20261214)
    galat = 1 + .30 * np.clip(np.random.default_rng(20261224).normal(size=IT), -1.9, 1.9)
    rk = np.random.default_rng(20261225)
    nk = 1 + LAIN if sk is not None else 1
    kab = KAB if sk is not None else np.zeros(M, int)
    ukuran = np.bincount(kab, minlength=nk) / M
    biaya, mn, tambah = np.zeros(IT), np.zeros((IT, nk)), np.zeros(IT)
    for i in range(IT):
        mq, s = rng.uniform(.22, .33) * q / .275, rng.uniform(.8, 1.4)
        q0 = rng.lognormal(np.log(mq) - s * s / 2, s, M)
        a = -np.log(1 - rng.uniform(.05, .30, M))
        m = rng.triangular(20.3, 59.6, 198.1)
        c = m * rng.lognormal(-.045, .3, M) * 1e6
        icp, ff = rng.uniform(60, 120), rng.uniform(.1, .4)
        u = rng.random(M)
        if sk:
            g = rk.lognormal(0, sk, nk)
            q0 = q0 * (g / (g * ukuran).sum())[kab]
        if ps:
            keras = rk.random(M) < ps
            c = np.where(keras, SULIT, c)
        leg = q0 <= .1
        te = np.clip(np.where(leg, 1, np.ceil(np.log(np.maximum(q0, .1) / .1) / a)).astype(int), 1, Y)
        fail = (u < ff) & ~leg
        tc = np.where(fail, np.minimum(te, 3), te)
        biaya[i] = m
        if ps:
            tambah[i] = keras.sum() * SC * SULIT
        for k in range(nk):
            h = ~leg & (kab == k)
            if not h.any():
                continue
            af, tcf, tef, cf = a[h][:, None], tc[h], te[h], c[h]
            pf = 365 * q0[h][:, None] * (np.exp(-af * (T - 1)) - np.exp(-af * T)) / af
            prod = np.where(T <= tcf[:, None], pf, 0).sum(0) * SC
            cum = np.cumsum(np.where(T <= tef[:, None], pf, 0), 1)
            al = tcf[:, None] > T
            proj = ((cum[:, -1:] - cum) * al).sum(0) * SC
            rem = (cf[:, None] * al).sum(0) * SC
            close = np.bincount(tcf - 1, weights=cf, minlength=Y) * SC
            mn[i, k] = dana(icp * KURS, prod, close, proj, rem, galat[i])
    ok = biaya <= 60
    aman = mn >= 0
    r3 = lambda x: round(float(x), 3)
    return [q, "" if sk is None else sk, ps, r3(aman[:, 0].mean()), r3(aman[ok, 0].mean()),
            r3(aman[:, 1:].mean()) if nk > 1 else "", r3(aman[ok, 1:].mean()) if nk > 1 else "",
            r3(np.percentile(-mn.sum(1)[ok], 90) / 1e12), r3(np.median(tambah) / 1e12),
            r3((aman[ok].sum(1) >= nk - 2).mean()) if nk > 1 else ""]


if __name__ == "__main__":
    kasus = [(q, s, 0) for q in (.275, .645) for s in (None, 0, .25, .5)] + [(q, None, p) for q in (.275, .645) for p in (.005, .01, .03)]
    with ProcessPoolExecutor(4) as ex:
        hasil = list(ex.map(jalan, kasus))
    kepala = ["rerata_bph", "sebaran_antarkabupaten", "porsi_sumur_sulit", "nasional_atau_muba_semua", "nasional_atau_muba_le60",
              "kabupaten_lain_semua", "kabupaten_lain_le60", "jumlah_talangan_P90_le60_rp_T", "tambahan_liabilitas_P50_rp_T", "paling_banyak_dua_kabupaten_defisit_le60"]
    with open(os.path.join(OUT, "kabupaten_dan_sumur_sulit.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([kepala] + hasil)
    for b in hasil:
        print(b)
