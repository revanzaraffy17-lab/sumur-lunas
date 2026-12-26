"""Simulasi Monte Carlo kecukupan Dana Pasca-Sumur untuk ~45 ribu sumur.

Pengganti kuesioner: semua input dari data terbuka/literatur, ketidakpastian
dimodelkan sebagai sebaran. Hasil berlabel TURUNAN.

Logika:
- Tiap iterasi membangkitkan 5.000 sumur sampel (diskalakan ke 45.095).
- Produksi awal per sumur lognormal; rerata dikalibrasi ke 10.000-15.000 bopd
  nasional / 45.095 sumur (0,22-0,33 bopd).
- Sumur ditutup saat produksi turun ke batas ekonomi 0,1 bopd, atau dipaksa
  tutup di akhir tahun ke-3 = 2029 (gagal standar, Permen ESDM 14/2025 Ps. 13 & 15;
  tahun ke-1 = 2027, tahun pungutan pertama).
- Sumur yang sejak awal di bawah 0,1 bopd = LIABILITAS WARISAN (tidak bisa
  dibiayai pungutan karena hampir tidak berproduksi).
- Sumur lain = LIABILITAS MASA DEPAN, dibiayai pungutan x% ICP di dana bersama.

Jalankan: python3 monte_carlo_dana.py <folder_output>
"""
import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
rng = np.random.default_rng(20261214)

N_TOTAL = 45_095            # [resmi] ESDM 2025
N_SAMPLE = 5_000
SCALE = N_TOTAL / N_SAMPLE
N_ITER = 2_000
YEARS = 30
KURS = 18_400               # [laporan] Kontan Des 2026
Q_EC = 0.1                  # bopd, batas ekonomi [asumsi]
R = 0.04                    # bunga rekening [asumsi]
# Tahun ke-1 = 2027, tahun pungutan pertama (uji coba). Periode penanganan sementara
# berakhir 2029 (Permen ESDM 14/2025 Pasal 13 ayat 3: 4 tahun sejak Juni 2025),
# jadi sumur gagal standar ditutup paksa pada akhir tahun ke-3. [resmi + asumsi]
TAHUN_TUTUP_PAKSA = 3
COST_TRI = (20.3, 59.6, 198.1)   # Rp juta, dari model_dana.py [turunan]
RATES = np.array([0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10])

C1, C2, C3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": AXIS,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


def fmt_id(x, dec=0):
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


t_idx = np.arange(1, YEARS + 1)
res = {k: [] for k in ["legacy_T", "future_T", "share_legacy", "nat_bopd", "mean_cost", "icp"]}
no_deficit = np.zeros((N_ITER, len(RATES)), dtype=bool)
need_cap = np.zeros((N_ITER, len(RATES)))
coverage = np.zeros((N_ITER, len(RATES)))

for i in range(N_ITER):
    mean_q = rng.uniform(0.22, 0.33)
    sigma = rng.uniform(0.8, 1.4)
    mu = np.log(mean_q) - sigma ** 2 / 2
    q0 = rng.lognormal(mu, sigma, N_SAMPLE)
    D = rng.uniform(0.05, 0.30, N_SAMPLE)
    a = -np.log(1 - D)
    mean_cost = rng.triangular(*COST_TRI)                     # Rp juta, sistematik
    cost = mean_cost * rng.lognormal(-0.045, 0.3, N_SAMPLE) * 1e6   # variasi antarsumur
    icp = rng.uniform(60, 120)
    f_fail = rng.uniform(0.10, 0.40)

    legacy = q0 <= Q_EC
    t_ec = np.where(legacy, 1, np.ceil(np.log(np.maximum(q0, Q_EC) / Q_EC) / a)).astype(int)
    t_ec = np.clip(t_ec, 1, YEARS)
    fail = (rng.random(N_SAMPLE) < f_fail) & ~legacy
    t_close = np.where(fail, np.minimum(t_ec, TAHUN_TUTUP_PAKSA), t_ec)

    # produksi tahunan (bbl) sampai tahun tutup, sumur masa depan saja
    fut = ~legacy
    qf, af, tc = q0[fut], a[fut], t_close[fut]
    T = t_idx[None, :]
    prod = 365 * qf[:, None] * (np.exp(-af[:, None] * (T - 1)) - np.exp(-af[:, None] * T)) / af[:, None]
    prod = np.where(T <= tc[:, None], prod, 0.0)
    prod_year = prod.sum(axis=0) * SCALE                      # bbl/th, skala nasional
    close_cost_year = np.bincount(tc - 1, weights=cost[fut], minlength=YEARS) * SCALE

    res["legacy_T"].append(cost[legacy].sum() * SCALE / 1e12)
    res["future_T"].append(cost[fut].sum() * SCALE / 1e12)
    res["share_legacy"].append(legacy.mean())
    res["nat_bopd"].append(q0.sum() * SCALE)
    res["mean_cost"].append(mean_cost)
    res["icp"].append(icp)

    for j, rate in enumerate(RATES):
        levy = rate * icp * KURS
        bal, min_bal, fv_in = 0.0, 0.0, 0.0
        for t in range(YEARS):
            bal = bal * (1 + R) if bal > 0 else bal
            bal += levy * prod_year[t] - close_cost_year[t]
            min_bal = min(min_bal, bal)
            fv_in += levy * prod_year[t]
        no_deficit[i, j] = min_bal >= 0
        need_cap[i, j] = -min_bal / 1e12
        coverage[i, j] = fv_in / close_cost_year.sum()

for k in res:
    res[k] = np.array(res[k])


def pct(x, p):
    return float(np.percentile(x, p))


summary = {
    "iterasi": N_ITER,
    "sumur_sampel_per_iterasi": N_SAMPLE,
    "kalibrasi_produksi_nasional_bopd_P10_P50_P90": [round(pct(res["nat_bopd"], p)) for p in (10, 50, 90)],
    "porsi_sumur_warisan_q0_le_0.1_P10_P50_P90": [round(pct(res["share_legacy"], p), 3) for p in (10, 50, 90)],
    "liabilitas_warisan_rp_T_P10_P50_P90": [round(pct(res["legacy_T"], p), 2) for p in (10, 50, 90)],
    "liabilitas_masa_depan_rp_T_P10_P50_P90": [round(pct(res["future_T"], p), 2) for p in (10, 50, 90)],
    "per_tarif": [],
}
rows = []
for j, rate in enumerate(RATES):
    d = {
        "tarif_persen_ICP": round(rate * 100),
        "peluang_tanpa_defisit": round(float(no_deficit[:, j].mean()), 3),
        "rasio_cakupan_P50": round(pct(coverage[:, j], 50), 2),
        "modal_talangan_rp_T_P50": max(0.0, round(pct(need_cap[:, j], 50), 2)),
        "modal_talangan_rp_T_P90": max(0.0, round(pct(need_cap[:, j], 90), 2)),
    }
    summary["per_tarif"].append(d)
    rows.append(list(d.values()))

# peluang tanpa defisit bersyarat: biaya rata-rata dan ICP
cond = []
for cl, cmask in (("biaya rerata <= Rp60 juta", res["mean_cost"] <= 60), ("biaya rerata > Rp60 juta", res["mean_cost"] > 60)):
    for il, imask in (("ICP < USD90", res["icp"] < 90), ("ICP >= USD90", res["icp"] >= 90)):
        m = cmask & imask
        cond.append({"kondisi": cl + ", " + il, "n_iterasi": int(m.sum()),
                     **{f"peluang_{int(r*100)}pct": round(float(no_deficit[m, j].mean()), 2)
                        for j, r in enumerate(RATES) if int(round(r * 100)) in (3, 5, 8, 10)}})
summary["bersyarat"] = cond

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "monte_carlo_ringkasan.json"), "w") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
with open(os.path.join(OUT, "monte_carlo_per_tarif.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["tarif_persen_ICP", "peluang_tanpa_defisit", "rasio_cakupan_P50",
                "modal_talangan_rp_T_P50", "modal_talangan_rp_T_P90"])
    w.writerows(rows)

# ------------------------------------------------ Gambar L5: dua panel (small multiples)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.6, 3.8))
x = RATES * 100
p = no_deficit.mean(axis=0) * 100
ax1.plot(x, p, color=C1, lw=2, marker="o", ms=5, markeredgecolor="white")
for xv, pv in zip(x, p):
    if xv in (3, 5, 7, 10):
        ax1.annotate(f"{fmt_id(pv)}%", (xv, pv), xytext=(0, 8), textcoords="offset points",
                     ha="center", fontsize=8.5, color=INK)
low = res["mean_cost"] <= 60
p_low = no_deficit[low].mean(axis=0) * 100
ax1.plot(x, p_low, color=C3, lw=2, ls=(0, (4, 2)), marker="s", ms=5, markeredgecolor="white")
for xv, pv in zip(x, p_low):
    if xv in (5,):
        ax1.annotate(f"{fmt_id(pv)}%", (xv, pv), xytext=(-4, 8), textcoords="offset points",
                     ha="right", fontsize=8.5, color=INK)
ax1.text(1.2, 104, "hijau: biaya rerata <= Rp60 juta", fontsize=8, color=INK, va="top", ha="left")
ax1.text(7.3, 33, "biru: semua\nskenario biaya", fontsize=8, color=INK, va="top", ha="left")
ax1.set_ylim(0, 112)
ax1.set_xlim(0.5, 10.5)
ax1.set_xticks([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
ax1.set_xlabel("Pungutan (% ICP)")
ax1.set_ylabel("Peluang dana tidak pernah defisit (%)")
ax1.set_title("a. Sumur yang masih hidup", loc="left", fontsize=10, color=INK)

p50 = np.percentile(need_cap, 50, axis=0)
p90 = np.percentile(need_cap, 90, axis=0)
ax2.fill_between(x, p50, p90, color=C2, alpha=0.18, linewidth=0)
ax2.plot(x, p50, color=C2, lw=2, marker="o", ms=5, markeredgecolor="white")
ax2.plot(x, p90, color=C2, lw=1.2, ls=(0, (3, 2)))
ax2.text(x[1] + 0.2, p90[1] + 0.05, "P90", fontsize=8.5, color=INK, va="bottom")
ax2.text(x[0] - 0.1, p50[0] - 0.12, "P50", fontsize=8.5, color=INK, va="top", ha="left")
ax2.set_xlim(0.5, 10.5)
ax2.set_xticks([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
ax2.set_ylim(bottom=0)
ax2.set_xlabel("Pungutan (% ICP)")
ax2.set_ylabel("Modal talangan yang dibutuhkan (Rp T)")
ax2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt_id(v, 1)))
ax2.set_title("b. Talangan arus kas sumur hidup", loc="left", fontsize=10, color=INK)
fig.suptitle("Gambar L5. Simulasi Monte Carlo 2.000 iterasi: kecukupan dana bersama untuk sumur yang masih berproduksi",
             x=0.0, ha="left", fontsize=10.5, color=INK, y=1.02)
leg = summary["liabilitas_warisan_rp_T_P10_P50_P90"]
fig.text(0.0, -0.08,
         "Turunan. Di luar grafik: liabilitas WARISAN (sumur < 0,1 bopd sejak awal) Rp" + fmt_id(leg[1], 1)
         + " T (P50; P10-P90 Rp" + fmt_id(leg[0], 1) + "-" + fmt_id(leg[2], 1) + " T), perlu dana publik sekali jalan.\n"
         "Input acak: produksi lognormal (rerata 0,22-0,33 bopd), decline 5-30%, biaya segitiga Rp20-60-198 juta, ICP USD60-120,\n"
         "10-40% sumur gagal standar ditutup akhir tahun ke-3 (2029), bunga 4%, kurs Rp18.400/USD.",
         fontsize=7.5, color=INK2, va="top")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig_L5_monte_carlo.png"))
plt.close(fig)

print(json.dumps(summary, indent=2, ensure_ascii=False))
