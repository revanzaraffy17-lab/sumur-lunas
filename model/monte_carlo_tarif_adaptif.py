"""Uji aturan tarif adaptif "Tangga Lunas" untuk Dana Pasca-Sumur.

Perluasan dari monte_carlo_dana.py. Bangkitan acak IDENTIK (seed,
urutan, sebaran sama), jadi hasil tarif tetap 5% dan 8% harus sama dengan
monte_carlo_ringkasan.json. Yang ditambah hanya kebijakan tarif.

Kebijakan yang dibandingkan (semua untuk LIABILITAS MASA DEPAN, sumur > 0,1 bopd):
  T5   : tarif tetap 5% ICP
  T8   : tarif tetap 8% ICP
  TL   : Tangga Lunas. Mulai 5% ICP. Tiap akhir tahun pengelola dana menghitung
         rasio lunas proyeksi (RLp) dari data paspor sumur:
             RLp = (saldo + pungutan proyeksi dari sisa produksi sumur hidup
                    pada tarif berjalan) / sisa biaya tutup sumur hidup
         Proyeksi KONSERVATIF: tidak meramal sumur yang nanti ditutup paksa di
         tahun ke-3 (2029), tidak menghitung bunga. Bila RLp < 1, tarif tahun depan naik
         1 poin (maks 8%). Bila RLp > 1,2 tarif turun 1 poin (min 5%).
         Ada syarat kedua: sebelum akhir 2029, saldo ditambah
         pungutan proyeksi sampai 2029 harus menutup taksiran biaya tutup yang
         jatuh tempo sampai 2029 (gelombang penutupan paksa). Taksiran meleset
         acak 30%. Yang dipakai adalah rasio terkecil dari kedua syarat.
  TLv6 : aturan lama, tanpa syarat gelombang 2029.
  TLp / TLe50 / TLb50 : TL dengan taksiran gelombang tepat / meleset acak 50% /
         selalu separuh dari yang sebenarnya. Uji kepekaan.

Keluaran berlabel TURUNAN. Jalankan: python3 monte_carlo_tarif_adaptif.py <folder_output>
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
R = 0.04
COST_TRI = (20.3, 59.6, 198.1)
FLOOR, CAP = 0.05, 0.08
# Tahun ke-1 = 2027, tahun pungutan pertama (uji coba). Periode penanganan sementara
# berakhir 2029 (Permen ESDM 14/2025 Pasal 13 ayat 3: 4 tahun sejak Juni 2025),
# jadi sumur gagal standar ditutup paksa pada akhir tahun ke-3. [resmi + asumsi]
TAHUN_TUTUP_PAKSA = 3

POLICIES = ["T5", "T8", "TL", "TLv6", "TLp", "TLe50", "TLb50"]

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

t_idx = np.arange(1, YEARS + 1)

rec = {p: {k: np.zeros(N_ITER) for k in
           ("no_def", "cap_need", "bal_end", "coverage", "eff_rate", "years_at_cap", "max_rate",
            "rl_y2", "rl_y4")}
       for p in POLICIES}
mean_costs = np.zeros(N_ITER)
legacy_T = np.zeros(N_ITER)
icps = np.zeros(N_ITER)


def run_policy(policy, icp, prod_year, close_year, proj_rem, rem_liab, z):
    """Simulasi saldo 30 tahun untuk satu iterasi. Satuan Rp."""
    price = icp * KURS
    f = {"TL": 1 + SALAH_TAKSIR * z, "TLe50": 1 + 0.5 * z, "TLp": 1.0, "TLb50": 0.5}.get(policy)
    rate = {"T5": 0.05, "T8": 0.08}.get(policy, FLOOR)
    bal, min_bal, levy_tot, val_tot, at_cap, max_rate = 0.0, 0.0, 0.0, 0.0, 0, rate
    rl = {}
    for t in range(YEARS):
        bal = bal * (1 + R) if bal > 0 else bal
        levy = rate * price * prod_year[t]
        bal += levy - close_year[t]
        min_bal = min(min_bal, bal)
        levy_tot += levy
        val_tot += price * prod_year[t]
        at_cap += int(rate >= CAP - 1e-9 and prod_year[t] > 0)
        max_rate = max(max_rate, rate)
        if t in (1, TAHUN_TUTUP_PAKSA - 1):
            rl[t] = bal / rem_liab[t] if rem_liab[t] > 0 else np.nan
        if policy.startswith("TL") and rem_liab[t] > 0:
            # tinjauan akhir tahun ke-(t+1), menetapkan tarif tahun berikutnya
            rlp = (bal + rate * price * proj_rem[t]) / rem_liab[t]
            if f is not None:
                rlp = min(rlp, rasio_kas_gelombang(t, bal, rate, price, prod_year, close_year, f))
            if rlp < 1.0:
                rate = min(CAP, rate + 0.01)
            elif rlp > 1.2:
                rate = max(FLOOR, rate - 0.01)
    total_cost = close_year.sum()
    return {
        "no_def": float(min_bal >= 0),
        "cap_need": -min_bal / 1e12,
        "bal_end": bal / 1e12,
        "coverage": levy_tot / total_cost if total_cost > 0 else np.nan,
        "eff_rate": levy_tot / val_tot if val_tot > 0 else np.nan,
        "years_at_cap": at_cap,
        "max_rate": max_rate,
        "rl_y2": rl.get(1, np.nan),
        "rl_y4": rl.get(TAHUN_TUTUP_PAKSA - 1, np.nan),   # rasio lunas akhir 2029
    }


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
    prod_ec = np.where(T <= tec[:, None], prod_full, 0.0)       # proyeksi tanpa tutup paksa
    prod_year = prod.sum(axis=0) * SCALE
    close_year = np.bincount(tc - 1, weights=cf, minlength=YEARS) * SCALE

    # data paspor untuk tinjauan akhir tahun k = 1..30 (indeks 0..29)
    alive = tc[:, None] > T                                      # masih hidup setelah tahun k
    cum_ec = np.cumsum(prod_ec, axis=1)
    rem_ec = cum_ec[:, -1][:, None] - cum_ec                    # sisa produksi proyeksi setelah tahun k
    proj_rem = (rem_ec * alive).sum(axis=0) * SCALE
    rem_liab = (cf[:, None] * alive).sum(axis=0) * SCALE

    mean_costs[i] = mean_cost
    legacy_T[i] = cost[legacy].sum() * SCALE / 1e12
    icps[i] = icp
    for p in POLICIES:
        r = run_policy(p, icp, prod_year, close_year, proj_rem, rem_liab, galat[i])
        for k, v in r.items():
            rec[p][k][i] = v


def pct(x, q):
    return float(np.nanpercentile(x, q))


def summarize(mask):
    out = {}
    for p in POLICIES:
        d = rec[p]
        out[p] = {
            "n_iterasi": int(mask.sum()),
            "peluang_tanpa_defisit": round(float(d["no_def"][mask].mean()), 3),
            "talangan_maks_rp_T_P50": round(max(0.0, pct(d["cap_need"][mask], 50)), 2),
            "talangan_maks_rp_T_P90": round(max(0.0, pct(d["cap_need"][mask], 90)), 2),
            "peluang_saldo_akhir_tidak_negatif": round(float((d["bal_end"][mask] >= 0).mean()), 3),
            "saldo_akhir_rp_T_P10_P50_P90": [round(pct(d["bal_end"][mask], q), 2) for q in (10, 50, 90)],
            "rasio_cakupan_P50": round(pct(d["coverage"][mask], 50), 2),
            "tarif_efektif_rerata_persen_P10_P50_P90": [round(100 * pct(d["eff_rate"][mask], q), 2) for q in (10, 50, 90)],
            "porsi_iterasi_menyentuh_8persen": round(float((d["max_rate"][mask] >= CAP - 1e-9).mean()), 3),
            "rasio_lunas_akhir_tahun2_2028_persen_P10_P50_P90": [round(100 * pct(d["rl_y2"][mask], q), 1) for q in (10, 50, 90)],
            "rasio_lunas_akhir_2029_tahun3_persen_P10_P50_P90": [round(100 * pct(d["rl_y4"][mask], q), 1) for q in (10, 50, 90)],
        }
    return out


all_mask = np.ones(N_ITER, dtype=bool)
low_cost = mean_costs <= 60
summary = {
    "keterangan": "Turunan. Bangkitan identik dengan monte_carlo_dana.py (seed 20261214). "
                  "T5/T8 = tarif tetap; TL = Tangga Lunas naik/turun 1 poin per tahun (5-8%); "
                  "kini juga membaca kas menjelang gelombang 2029 (taksiran meleset acak 30%). "
                  "TLv6 = aturan lama; TLp, TLe50, TLb50 = taksiran tepat, meleset 50%, selalu separuh.",
    "semua_skenario_biaya": summarize(all_mask),
    "biaya_rerata_le_60_juta": summarize(low_cost),
    "biaya_rerata_gt_60_juta": summarize(~low_cost),
    "liabilitas_warisan_rp_T_P10_P50_P90": {
        "semua": [round(pct(legacy_T, q), 2) for q in (10, 50, 90)],
        "biaya_le_60_juta": [round(pct(legacy_T[low_cost], q), 2) for q in (10, 50, 90)],
    },
    "TL_surplus_akhir_dibagi_warisan_biaya_le_60_juta_P10_P50_P90": [
        round(pct(rec["TL"]["bal_end"][low_cost] / legacy_T[low_cost], q), 2) for q in (10, 50, 90)],
}
with open(os.path.join(OUT, "tarif_adaptif_ringkasan.json"), "w") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

with open(os.path.join(OUT, "tarif_adaptif_per_kebijakan.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["kondisi_biaya", "kebijakan", "peluang_tanpa_defisit", "talangan_maks_P50_rp_T",
                "talangan_maks_P90_rp_T", "peluang_saldo_akhir_tidak_negatif", "rasio_cakupan_P50",
                "tarif_efektif_P50_persen", "porsi_iterasi_menyentuh_8persen"])
    for cond_name, block in (("semua", summary["semua_skenario_biaya"]),
                             ("biaya<=60jt", summary["biaya_rerata_le_60_juta"]),
                             ("biaya>60jt", summary["biaya_rerata_gt_60_juta"])):
        for p, d in block.items():
            w.writerow([cond_name, p, d["peluang_tanpa_defisit"], d["talangan_maks_rp_T_P50"],
                        d["talangan_maks_rp_T_P90"], d["peluang_saldo_akhir_tidak_negatif"],
                        d["rasio_cakupan_P50"], d["tarif_efektif_rerata_persen_P10_P50_P90"][1],
                        d["porsi_iterasi_menyentuh_8persen"]])

print(json.dumps(summary, indent=2, ensure_ascii=False))
