"""Uji adu skema (Lampiran 9). Keluaran TURUNAN.

Bangkitan acak identik dengan monte_carlo_tarif_adaptif.py (benih 20261214). Pertanyaan:
1. Bila aturan yang sudah ada dipasang pada sumur rakyat yang sama (pungutan rata Texas
   5/8 sen, Louisiana 4 sen, Ohio 10 sen per barel, usulan Purvis & Boettner 2025 USD3,43 per barel, tarif tetap 5% ICP), berapa bagian biaya tutup sumur
   hidup yang terbayar dan berapa peluang dana tidak pernah defisit?
2. Berapa porsi sumur yang mampu melunasi dirinya sendiri bila setiap sumur menabung
   sendiri (tanpa dana bersama)?
3. Seberapa besar kumpulan sumur agar dana bersama bekerja (126 sumur sampai kabupaten)?
4. Bagaimana peluang berubah menurut biaya rerata per sumur?

Jalankan: python3 uji_pembanding_skema.py <folder_output> [rerata_bph]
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
T = np.arange(1, Y + 1)[None, :]
SKEMA = ["Texas", "Louisiana", "Ohio", "Usulan AS 2025", "T5", "TL"]
KUMPULAN = [126, 500, 2000]


def dana(price, prod, close, proj, rem, f, mode, sen=0.0):
    """Saldo 30 tahun. Kembali: saldo minimum, total pungutan, saldo akhir."""
    rate, bal, mn, levy = 0.05, 0.0, 0.0, 0.0
    for t in range(Y):
        bal = bal * 1.04 if bal > 0 else bal
        x = (sen * KURS if sen else rate * price) * prod[t]
        levy += x
        bal += x - close[t]
        mn = min(mn, bal)
        if mode == "TL" and rem[t] > 0:
            r = (bal + rate * price * proj[t]) / rem[t]
            if t < 2:
                need = f * close[t + 1:3].sum()
                if need > 0:
                    r = min(r, (bal + rate * price * prod[t + 1:3].sum()) / need)
            rate = min(.08, rate + .01) if r < 1 else max(.05, rate - .01) if r > 1.2 else rate
    return mn, levy, bal


biaya = np.zeros(IT)
aman = {s: np.zeros(IT) for s in SKEMA}
porsi = {s: np.zeros(IT) for s in SKEMA}
bayar_T = np.zeros(IT)          # biaya tutup sumur hidup yang terbayar pungutan TL, Rp triliun
mandiri = np.zeros(IT)
kump = {k: np.zeros(IT) for k in KUMPULAN}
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
    P = np.where(T <= tcf[:, None], pf, 0)
    cum = np.cumsum(np.where(T <= tef[:, None], pf, 0), 1)
    al = tcf[:, None] > T
    price = icp * KURS
    PJ = (cum[:, -1:] - cum) * al
    prod, proj = P.sum(0) * SC, PJ.sum(0) * SC
    rem = (cf[:, None] * al).sum(0) * SC
    close = np.bincount(tcf - 1, weights=cf, minlength=Y) * SC
    tot = close.sum()
    biaya[i] = m
    for sk, mode, sen in (("Texas", "", .00625), ("Louisiana", "", .04), ("Ohio", "", .10),
                         ("Usulan AS 2025", "", 3.43), ("T5", "", 0), ("TL", "TL", 0)):
        mn, lv, _ = dana(price, prod, close, proj, rem, galat[i], mode, sen)
        aman[sk][i], porsi[sk][i] = mn >= 0, min(1, lv / tot)
    bayar_T[i] = min(lv, tot) / 1e12
    # tiap sumur menabung sendiri: 5% ICP, bunga 4%, sampai sumur itu ditutup
    bunga = 1.04 ** np.maximum(tcf[:, None] - T, 0)
    mandiri[i] = ((.05 * price * P * bunga).sum(1) >= cf).mean()
    for k in KUMPULAN:
        n = min(k, len(cf))
        cl = np.bincount(tcf[:n] - 1, weights=cf[:n], minlength=Y)
        mn, _, _ = dana(price, P[:n].sum(0), cl, PJ[:n].sum(0), (cf[:n, None] * al[:n]).sum(0), galat[i], "TL")
        kump[k][i] = mn >= 0

ok = biaya <= 60
rows = [["ukuran", "semua_biaya", "biaya_rerata_le_60jt", "label"]]
for sk in SKEMA:
    rows.append([f"{sk}: peluang tanpa defisit", round(aman[sk].mean(), 3), round(aman[sk][ok].mean(), 3), "turunan"])
    rows.append([f"{sk}: porsi biaya tutup terbayar pungutan P50", round(np.median(porsi[sk]), 4), round(np.median(porsi[sk][ok]), 4), "turunan"])
rows.append(["Menabung sendiri: porsi sumur hidup yang lunas P50", round(np.median(mandiri), 3), round(np.median(mandiri[ok]), 3), "turunan"])
for k in KUMPULAN:
    rows.append([f"Tangga Lunas, kumpulan {k} sumur: peluang tanpa defisit", round(kump[k].mean(), 3), round(kump[k][ok].mean(), 3), "turunan"])
rows.append(["TL: biaya tutup yang terbayar pungutan, Rp triliun P50", round(np.median(bayar_T), 2), round(np.median(bayar_T[ok]), 2), "turunan"])
rows.append(["TL: porsi terbayar P10", round(np.percentile(porsi["TL"], 10), 3), round(np.percentile(porsi["TL"][ok], 10), 3), "turunan"])
for lo, hi in ((20, 40), (40, 60), (60, 80), (80, 100), (100, 199)):
    z = (biaya > lo) & (biaya <= hi)
    rows.append([f"Tangga Lunas, biaya rerata Rp{lo}-{hi} juta (n={int(z.sum())}): peluang; porsi terbayar P50",
                 round(aman["TL"][z].mean(), 3), round(np.median(porsi["TL"][z]), 3), "turunan"])
with open(os.path.join(OUT, f"pembanding_skema{AKHIR}.csv"), "w", newline="") as f:
    csv.writer(f).writerows(rows)
for r in rows:
    print(*r, sep=' | ')
