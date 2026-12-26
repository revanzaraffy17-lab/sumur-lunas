"""Uji daftar audit paspor (Lampiran 9). Keluaran TURUNAN dari data sintetis.

Tiap sumur melapor produksi bulanan selama 24 bulan: garis Arps (log linear) ditambah derau
pengukuran. 10% sumur memotong laporannya, mulai mendadak pada bulan ke-9 sampai ke-20 atau
sejak bulan pertama. Skor audit = penurunan mendadak terbesar terhadap garis Arps sumur itu
sendiri (uji titik ubah). Sumur dengan 10% skor tertinggi diaudit. Pembanding: audit acak 10%.

Jalankan: python3 uji_audit_laporan.py <folder_output>
"""
import csv, os, sys
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = np.random.default_rng(20261224)
B, N, ULANG = 24, 2000, 40
t = np.arange(B)
X, _ = np.linalg.qr(np.c_[np.ones(B), t])
arah = []
for c in range(4, 21):
    h = (t >= c).astype(float)
    h -= X @ (X.T @ h)
    arah.append(h / np.linalg.norm(h))
H = np.array(arah).T                       # bulan x titik ubah


def tertangkap(derau, potong, sejak_awal):
    out = []
    for _ in range(ULANG):
        a = -np.log(1 - rng.uniform(.05, .30, N)) / 12
        curang = rng.random(N) < .10
        mulai = np.zeros(N) if sejak_awal else rng.integers(8, 20, N)
        y = -a[:, None] * t + rng.normal(0, derau, (N, B))
        y += np.log(1 - potong) * (curang[:, None] & (t >= mulai[:, None]))
        skor = (-(y - (y @ X) @ X.T) @ H).max(1)
        pilih = np.argsort(skor)[-N // 10:]
        out.append(curang[pilih].sum() / curang.sum())
    return float(np.mean(out))


rows = [["derau_uji", "produksi_disembunyikan", "tertangkap_bila_mendadak", "tertangkap_bila_sejak_awal", "audit_acak", "label"]]
for d in (.10, .20, .30):
    for p in (.20, .30, .50):
        rows.append([d, p, round(tertangkap(d, p, False), 3), round(tertangkap(d, p, True), 3), .10, "turunan, data sintetis"])
with open(os.path.join(OUT, "audit_laporan.csv"), "w", newline="") as f:
    csv.writer(f).writerows(rows)
for r in rows: print(r)
