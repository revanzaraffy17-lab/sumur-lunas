"""Uji skema "tutup dulu, tanah menyusul" menurut peta jalan. Keluaran TURUNAN.

Bangkitan sumur, jadwal (126 sumur pada 2027, semua kabupaten 2028), antrean gelombang 2029 tiga tahun, dan aturan
Tangga Lunas sama dengan uji_peta_jalan.py (M, benih, dan urutan undian identik). Bedanya: biaya dipecah dua.
  tutup : penyumbatan, pemulihan dasar, dan kontingensi (juta rupiah): segitiga 17,5 / 40,9 / 117. Batas bawah dan modus dari
          Tabel L2.1 tanpa pemulihan tanah; batas atas dinaikkan dari 81 ke 117 mengikuti batas atas Tabel L2.9.
  tanah : pemulihan tanah tercemar lama: segitiga 2,8 / 18,75 / 117 (Tabel L2.1 dengan kontingensi).
Skema gabung = pungutan menanggung keduanya (biaya 20,3/59,6/198,1). Skema tutup = pungutan hanya menanggung tutup;
sisa saldo akhir program baru dipakai untuk tanah. Jalankan: python3 uji_tutup_dulu.py <folder_output> [iterasi]
"""
import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IT, M, Y, KURS = int(sys.argv[2]) if len(sys.argv) > 2 else 2000, 5000, 30, 18_400
SC = 45_095 / M
T = np.arange(1, Y + 1)[None, :]
IK = np.array([126 / 45_095, 1, 1])
ATURAN = {"TL": (.05, .08, 0), "T5": (.05, .05, 0), "T8": (.08, .08, 0), "TL+KKKS2": (.05, .08, .02)}
TINGKAT = (.1375, .206, .275, .375, .645)


def dana(price, prod, close, proj, rem, f, lo, hi, tambah):
    rate, bal, mn, pungut, jalur = lo, 0., 0., 0., []
    for t in range(Y):
        bal = bal * 1.04 if bal > 0 else bal
        m = (rate + tambah) * price * prod[t]
        pungut += m; bal += m - close[t]; mn = min(mn, bal); jalur.append(rate)
        if hi > lo and rem[t] > 0:
            x = (bal + (rate + tambah) * price * proj[t]) / rem[t]
            if t < 2:
                need = f * close[t + 1:3].sum()
                if need > 0:
                    x = min(x, (bal + (rate + tambah) * price * prod[t + 1:3].sum()) / need)
            rate = min(hi, rate + .01) if x < 1 else max(lo, rate - .01) if x > 1.2 else rate
    return mn, bal, pungut, max(jalur)


def jalan(q):
    rng = np.random.default_rng(20261214); r2 = np.random.default_rng(20270102); r3 = np.random.default_rng(20270103)
    galat = 1 + .30 * np.clip(np.random.default_rng(20261224).normal(size=IT), -1.9, 1.9)
    R, L = {}, []
    for i in range(IT):
        mq, s = rng.uniform(.22, .33) * q / .275, rng.uniform(.8, 1.4)
        q0 = rng.lognormal(np.log(mq) - s * s / 2, s, M)
        a = -np.log(1 - rng.uniform(.05, .30, M))
        m = rng.triangular(20.3, 59.6, 198.1); e = rng.lognormal(-.045, .3, M) * 1e6
        icp, ff = rng.uniform(60, 120), rng.uniform(.1, .4)
        tu, sempit, ta = r2.triangular(17.5, 40.9, 117), r2.triangular(17.5, 40.9, 81.1), r2.triangular(2.8, 18.75, 117)
        lebar = r3.triangular(17.5, 40.9, 209)
        leg = q0 <= .1
        te = np.clip(np.where(leg, 1, np.ceil(np.log(np.maximum(q0, .1) / .1) / a)).astype(int), 1, Y)
        fail = (rng.random(M) < ff) & ~leg
        tc = np.where(fail, np.minimum(te, 3), te); h = ~leg
        af, tcf, tef, ef = a[h][:, None], tc[h], te[h], e[h]
        pf = 365 * q0[h][:, None] * (np.exp(-af * (T - 1)) - np.exp(-af * T)) / af
        p = np.where(T <= tcf[:, None], pf, 0).sum(0) * SC
        cum = np.cumsum(np.where(T <= tef[:, None], pf, 0), 1); al = tcf[:, None] > T
        proj = ((cum[:, -1:] - cum) * al).sum(0) * SC
        rem = (ef[:, None] * al).sum(0) * SC
        cl = np.bincount(tcf - 1, weights=ef, minlength=Y) * SC; tot = cl.sum()
        Rp = ef[fail[h] & (tef >= 3)].sum() * SC
        cl[2] -= Rp; cl[2:5] += Rp / 3
        for j in range(2):
            rem[2 + j] += Rp * (2 - j) / 3
        p[:3] *= IK; cl[:3] *= IK
        W = e[leg].sum() * SC
        L.append((leg.mean(), W * tu / 1e12, tot * tu / 1e12, (tot + W) * ta / 1e12, (tot + W) * tu / 1e12, tu))
        for nm, c in (("gabung", m), ("tutup", tu), ("tutup, batas atas Rp81 juta", sempit), ("tutup, batas atas Rp209 juta", lebar), ("tutup, semua Rp77 juta", 77.)):
            for an, (lo, hi, tb) in ATURAN.items():
                mn, bal, pg, mx = dana(icp * KURS, p, cl * c, proj, rem * c, galat[i], lo, hi, tb)
                R.setdefault((nm, an), []).append((mn >= 0, min(1, pg / (tot * c)), max(0, -mn) / 1e12, bal >= 0,
                                                   min(1, max(0, bal) / (tot * ta)), mx >= .0799, c))
    L = np.array(L); r = lambda x, n=3: round(float(x), n)
    a = []
    for (nm, an), v in R.items():
        v = np.array(v, float)
        pita = [("semua", 0, 999)] + ([("<=45", 0, 45), ("45-70", 45, 70), (">70", 70, 999)] if nm == "tutup" else [])
        for b, lo, hi in pita:
            w = v[(v[:, 6] > lo) & (v[:, 6] <= hi)]
            a.append([q, nm, an, b, r(len(w) / IT), r(w[:, 0].mean()), r(np.median(w[:, 1])), r(np.percentile(w[:, 1], 10)),
                      r(np.percentile(w[:, 2], 90), 2), r(w[:, 3].mean()), r(np.median(w[:, 4])), r(w[:, 5].mean()), "turunan"])
    l = [[q, n] + [r(np.percentile(L[:, k], x), 2) for x in (10, 50, 90)] + ["turunan"] for k, n in enumerate(
        ("porsi warisan", "tutup warisan (T)", "tutup masa depan (T)", "tanah lama semua sumur (T)", "tutup semua sumur (T)", "biaya tutup rerata (juta)"))]
    return a, l


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        H = list(ex.map(jalan, TINGKAT))
    for nama, k, kepala in (("tutup_dulu.csv", 0, ["rerata_bph", "skema", "aturan_tarif", "biaya_tutup_rerata_rp_juta", "porsi_iterasi", "tanpa_defisit",
                             "porsi_terbayar_P50", "porsi_terbayar_P10", "talangan_P90_rp_T", "saldo_akhir_tidak_negatif", "tanah_terbayar_sisa_saldo_P50", "pernah_8_persen", "label"]),
                            ("tutup_dulu_liabilitas.csv", 1, ["rerata_bph", "ukuran", "P10", "P50", "P90", "label"])):
        b = [x for h in H for x in h[k]]
        with open(os.path.join(OUT, nama), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([kepala] + b)
        for x in b:
            print(*x)
