"""Basis pungutan Sumur Lunas: barel terjual ke KKKS lawan produksi terukur di paspor.

Dibuat 15 Desember 2026. Semua keluaran TURUNAN.

Bangkitan acak IDENTIK dengan monte_carlo_dana.py dan monte_carlo_tarif_adaptif.py
(seed 20261214, urutan dan sebaran sama), jadi baris "basis terjual, kebocoran 0%"
harus sama dengan tarif_adaptif_ringkasan.json (Tangga Lunas, biaya rerata <= Rp60 juta:
lihat berkas itu; kini Tangga Lunas juga membaca gelombang penutupan 2029;
tahun ke-1 = 2027, tutup paksa akhir 2029 = tahun ke-3).

Dua basis pungutan yang dibandingkan:
  terjual : pungutan dipotong KKKS hanya dari barel yang dibeli KKKS. Bila porsi L
            produksi dijual ke kilang ilegal, pungutan dan proyeksi Tangga Lunas ikut
            turun (1 - L), padahal minyak yang bocor tetap menguras sumur, jadi jadwal
            habis dan biaya tutup TIDAK berubah.
  terukur : KKKS memotong tarif x produksi TERUKUR di paspor (uji tangki ukur berkala,
            dialokasikan per sumur) dari pembayaran ke pengelola. Kebocoran tidak lagi
            mengurangi dana; yang tersisa hanya porsi produksi yang tidak terukur (u).
            Secara matematis basis terukur dengan porsi tak terukur u sama dengan basis
            terjual dengan kebocoran L = u.

Keluaran tambahan:
  - Margin pengelola per barel terukur pada basis terukur:
        margin = 10% x (1 - L) - tarif berjalan      (persen ICP)
    (KKKS membayar 80% ICP untuk barel terjual, pengelola membayar penambang paling
    tinggi 70% ICP untuk barel yang sama; pungutan dipotong atas semua barel terukur.)
  - Kepekaan bunga rekening (4% dasar, 2%, 0%) sebagai pengganti eskalasi biaya,
    karena biaya tutup dan ICP diperlakukan konstan dalam satu iterasi.

Jalankan: python3 monte_carlo_basis_pungutan.py <folder_output>
"""
import csv
import json
import os
import sys

import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261214)   # sama dengan monte_carlo_dana.py

N_TOTAL = 45_095
N_SAMPLE = 5_000
SCALE = N_TOTAL / N_SAMPLE
N_ITER = 2_000
YEARS = 30
KURS = 18_400
Q_EC = 0.1
COST_TRI = (20.3, 59.6, 198.1)
FLOOR, CAP = 0.05, 0.08
# Tahun ke-1 = 2027, tahun pungutan pertama (uji coba). Periode penanganan sementara
# berakhir 2029 (Permen ESDM 14/2025 Pasal 13 ayat 3: 4 tahun sejak Juni 2025),
# jadi sumur gagal standar ditutup paksa pada akhir tahun ke-3. [resmi + asumsi]
TAHUN_TUTUP_PAKSA = 3
SPREAD = 0.10          # 80% ICP dari KKKS dikurangi paling tinggi 70% ICP ke penambang

# skenario: (nama, porsi pungutan yang hilang, bunga)
LOSSES = [0.0, 0.05, 0.10, 0.20, 0.375, 0.50]
RATES_R = [0.04, 0.02, 0.0]
POLICIES = ["T5", "TL"]
t_idx = np.arange(1, YEARS + 1)

# Taksiran biaya gelombang 2029 yang dibaca Tangga Lunas tidak sempurna: meleset acak
# dengan simpangan baku 30% (satu undian per iterasi, aliran acak terpisah supaya
# bangkitan utama tetap identik dengan monte_carlo_dana.py). [asumsi]
SALAH_TAKSIR = 0.30
galat = np.clip(np.random.default_rng(20261224).normal(size=N_ITER), -1.9, 1.9)


def rasio_kas_gelombang(t, bal, rate, price, prod_year, close_year, f):
    """Kas sampai akhir 2029 dibagi taksiran biaya tutup yang jatuh tempo sampai 2029."""
    if t >= TAHUN_TUTUP_PAKSA - 1:
        return np.inf
    s = slice(t + 1, TAHUN_TUTUP_PAKSA)
    need = f * close_year[s].sum()
    return (bal + rate * price * prod_year[s].sum()) / need if need > 0 else np.inf


keys = ("no_def", "cap_need", "bal_end", "eff_rate", "rl_y4", "max_rate")
rec = {}
for p in POLICIES:
    for loss in LOSSES:
        rec[(p, loss, 0.04)] = {k: np.zeros(N_ITER) for k in keys}
for r_ in RATES_R[1:]:
    rec[("TL", 0.0, r_)] = {k: np.zeros(N_ITER) for k in keys}
rate_paths = np.zeros((N_ITER, YEARS))       # tarif TL basis dasar (untuk margin pengelola)
alive_prod = np.zeros((N_ITER, YEARS), dtype=bool)
mean_costs = np.zeros(N_ITER)


def run_policy(policy, icp, prod_year, close_year, proj_rem, rem_liab, loss, R, z):
    price = icp * KURS * (1 - loss)      # pungutan dan proyeksi ikut turun sebesar porsi yang hilang
    rate = {"T5": 0.05, "T8": 0.08}.get(policy, FLOOR)
    bal, min_bal, levy_tot, val_tot, max_rate = 0.0, 0.0, 0.0, 0.0, rate
    path = np.zeros(YEARS)
    rl4 = np.nan
    for t in range(YEARS):
        bal = bal * (1 + R) if bal > 0 else bal
        path[t] = rate
        levy = rate * price * prod_year[t]
        bal += levy - close_year[t]
        min_bal = min(min_bal, bal)
        levy_tot += levy
        val_tot += icp * KURS * prod_year[t]          # nilai seluruh produksi (termasuk yang hilang)
        max_rate = max(max_rate, rate)
        if t == TAHUN_TUTUP_PAKSA - 1:   # rasio lunas akhir 2029
            rl4 = bal / rem_liab[t] if rem_liab[t] > 0 else np.nan
        if policy == "TL" and rem_liab[t] > 0:
            rlp = (bal + rate * price * proj_rem[t]) / rem_liab[t]
            rlp = min(rlp, rasio_kas_gelombang(t, bal, rate, price, prod_year, close_year, 1 + SALAH_TAKSIR * z))
            if rlp < 1.0:
                rate = min(CAP, rate + 0.01)
            elif rlp > 1.2:
                rate = max(FLOOR, rate - 0.01)
    return {
        "no_def": float(min_bal >= 0),
        "cap_need": -min_bal / 1e12,
        "bal_end": bal / 1e12,
        "eff_rate": levy_tot / val_tot if val_tot > 0 else np.nan,
        "rl_y4": rl4,
        "max_rate": max_rate,
    }, path


for i in range(N_ITER):
    # ---- bangkitan identik dengan monte_carlo_dana.py
    mean_q = rng.uniform(0.22, 0.33)
    sigma = rng.uniform(0.8, 1.4)
    mu = np.log(mean_q) - sigma ** 2 / 2
    q0 = rng.lognormal(mu, sigma, N_SAMPLE)
    D = rng.uniform(0.05, 0.30, N_SAMPLE)
    a = -np.log(1 - D)
    mean_cost = rng.triangular(*COST_TRI)
    cost = mean_cost * rng.lognormal(-0.045, 0.3, N_SAMPLE) * 1e6
    icp = rng.uniform(60, 120)
    f_fail = rng.uniform(0.10, 0.40)

    legacy = q0 <= Q_EC
    t_ec = np.where(legacy, 1, np.ceil(np.log(np.maximum(q0, Q_EC) / Q_EC) / a)).astype(int)
    t_ec = np.clip(t_ec, 1, YEARS)
    fail = (rng.random(N_SAMPLE) < f_fail) & ~legacy
    t_close = np.where(fail, np.minimum(t_ec, TAHUN_TUTUP_PAKSA), t_ec)

    fut = ~legacy
    qf, af, tc, tec, cf = q0[fut], a[fut], t_close[fut], t_ec[fut], cost[fut]
    T = t_idx[None, :]
    prod_full = 365 * qf[:, None] * (np.exp(-af[:, None] * (T - 1)) - np.exp(-af[:, None] * T)) / af[:, None]
    prod = np.where(T <= tc[:, None], prod_full, 0.0)
    prod_ec = np.where(T <= tec[:, None], prod_full, 0.0)
    prod_year = prod.sum(axis=0) * SCALE
    close_year = np.bincount(tc - 1, weights=cf, minlength=YEARS) * SCALE

    alive = tc[:, None] > T
    cum_ec = np.cumsum(prod_ec, axis=1)
    rem_ec = cum_ec[:, -1][:, None] - cum_ec
    proj_rem = (rem_ec * alive).sum(axis=0) * SCALE
    rem_liab = (cf[:, None] * alive).sum(axis=0) * SCALE

    mean_costs[i] = mean_cost
    alive_prod[i] = prod_year > 0
    for (p, loss, R), d in rec.items():
        r, path = run_policy(p, icp, prod_year, close_year, proj_rem, rem_liab, loss, R, galat[i])
        for k, v in r.items():
            d[k][i] = v
        if p == "TL" and loss == 0.0 and R == 0.04:
            rate_paths[i] = path


def pct(x, q):
    return float(np.nanpercentile(x, q))


ctrl = mean_costs <= 60
rows = []
summary = {
    "keterangan": "Turunan. Bangkitan identik dengan monte_carlo_tarif_adaptif.py (seed 20261214). "
                  "porsi_hilang = kebocoran L pada basis terjual, atau porsi produksi tak terukur u "
                  "pada basis terukur. Bunga dasar 4% per tahun.",
    "n_iterasi_biaya_le_60_juta": int(ctrl.sum()),
    "skenario": [],
}
for (p, loss, R), d in rec.items():
    for cond, m in (("semua", np.ones(N_ITER, bool)), ("biaya<=60jt", ctrl)):
        row = {
            "kebijakan": p,
            "porsi_hilang": loss,
            "bunga": R,
            "kondisi_biaya": cond,
            "peluang_tanpa_defisit": round(float(d["no_def"][m].mean()), 3),
            "talangan_maks_P90_rp_T": round(max(0.0, pct(d["cap_need"][m], 90)), 2),
            "peluang_saldo_akhir_tidak_negatif": round(float((d["bal_end"][m] >= 0).mean()), 3),
            "tarif_efektif_P50_persen_atas_seluruh_produksi": round(100 * pct(d["eff_rate"][m], 50), 2),
            "rasio_lunas_akhir_2029_P10_P50_P90_persen": [round(100 * pct(d["rl_y4"][m], q), 2) for q in (10, 50, 90)],
            "peluang_rasio_lunas_2029_ge_30persen": round(float((d["rl_y4"][m] >= 0.30).mean()), 3),
            "peluang_rasio_lunas_2029_ge_20persen": round(float((d["rl_y4"][m] >= 0.20).mean()), 3),
            "porsi_iterasi_menyentuh_8persen": round(float((d["max_rate"][m] >= CAP - 1e-9).mean()), 3),
        }
        summary["skenario"].append(row)
        rows.append(row)

# margin pengelola pada basis terukur (tarif mengikuti jalur TL dasar), biaya terkendali
margin = {}
for L in (0.0, 0.2, 0.375, 0.5):
    mg = SPREAD * (1 - L) - rate_paths[ctrl]                    # persen ICP per barel terukur
    mg_alive = np.where(alive_prod[ctrl], mg, np.inf)
    worst = mg_alive.min(axis=1)
    margin[str(L)] = {
        "margin_tahun1_persen_ICP": round(100 * (SPREAD * (1 - L) - FLOOR), 2),
        "margin_terendah_selama_produksi_P50_persen_ICP": round(100 * float(np.median(worst)), 2),
        "peluang_margin_pernah_negatif": round(float((worst < -1e-12).mean()), 3),
    }
summary["margin_pengelola_basis_terukur_biaya_le_60_juta"] = margin
summary["ambang_kebocoran_margin_nol"] = {
    "tarif_5persen": round(1 - FLOOR / SPREAD, 3),
    "tarif_8persen": round(1 - CAP / SPREAD, 3),
}

with open(os.path.join(OUT, "basis_pungutan_ringkasan.json"), "w") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "basis_pungutan_sensitivitas.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["kebijakan", "porsi_hilang", "bunga", "kondisi_biaya", "peluang_tanpa_defisit",
                "talangan_maks_P90_rp_T", "peluang_saldo_akhir_tidak_negatif",
                "tarif_efektif_P50_persen", "rasio_lunas_2029_P10", "rasio_lunas_2029_P50",
                "rasio_lunas_2029_P90", "peluang_rl2029_ge_30", "peluang_rl2029_ge_20", "label"])
    for r in rows:
        w.writerow([r["kebijakan"], r["porsi_hilang"], r["bunga"], r["kondisi_biaya"],
                    r["peluang_tanpa_defisit"], r["talangan_maks_P90_rp_T"],
                    r["peluang_saldo_akhir_tidak_negatif"],
                    r["tarif_efektif_P50_persen_atas_seluruh_produksi"],
                    *r["rasio_lunas_akhir_2029_P10_P50_P90_persen"],
                    r["peluang_rasio_lunas_2029_ge_30persen"],
                    r["peluang_rasio_lunas_2029_ge_20persen"], "turunan"])
print(json.dumps(summary, indent=1, ensure_ascii=False))
