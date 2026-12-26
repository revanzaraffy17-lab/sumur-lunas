"""Model Dana Pasca-Sumur.

Menghitung:
1. Biaya penutupan + pemulihan per sumur dangkal (bottom-up, 3 skenario).
2. Pungutan per barel yang dibutuhkan agar dana per sumur cukup pada tahun T.
3. Berapa tahun sampai dana cukup bila pungutan = x% ICP.
4. Liabilitas total ~45 ribu sumur vs dana terkumpul vs kerugian lingkungan Muba.
5. Sensitivitas (tornado).

Semua angka hasil skrip ini berlabel TURUNAN. Input berlabel di dict SOURCES.
Jalankan: python3 model_dana.py <folder_output>
"""
import csv
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- input
KURS = 18_400            # Rp/USD, Kontan 11 Des 2026 (data pasar)
ICP_LOW = 65.0           # USD/bbl, kisaran ICP 2025 (ESDM: Okt 2025 63,62; Nov 2025 62,83)
ICP_HIGH = 110.0         # USD/bbl, ICP Okt 2026 117,24; proyeksi Nov 2026 103,94-108,94 (ESDM)
N_WELLS = 45_095         # sumur terinventarisasi (ESDM, 16 Okt 2025)
NAT_BOPD = 10_000        # potensi produksi (ESDM, 24 Okt 2025; Hukumonline: 10-15 ribu)
MUBA_DAMAGE_T = 6.2      # Rp triliun, kerugian lingkungan illegal drilling Muba (Walhi via Mongabay 2024)
R_ESCROW = 0.04          # bunga rekening bersama/deposito per tahun (ASUMSI)

# Produksi awal per sumur (bopd)
Q_SCEN = {
    "Rendah 0,25 bopd": 0.25,   # turunan: 10.000-15.000 bopd / 45.095 sumur = 0,22-0,33
    "Sedang 1,2 bopd": 1.2,     # turunan: 168 sumur -> ~200 bopd (detik, 30 Jul 2026)
    "Tinggi 2,5 bopd": 2.5,     # laporan: 2-3 bph per sumur (Kontan, 24 Okt 2025)
}
DECLINE = 0.15                  # decline eksponensial efektif per tahun (ASUMSI, Arps 1945)

# Biaya penutupan + pemulihan per sumur, Rp juta. (rendah, sedang, tinggi)
# Semua komponen ASUMSI dengan dasar yang ditulis di kolom 'dasar'.
COST_ITEMS = [
    ("Survei awal, uji gas (LEL/H2S), dokumentasi", 1.0, 2.0, 3.0,
     "asumsi; alat multi-gas detector sudah dipakai Pertamina EP saat menutup sumur ilegal (ideaa.id 2022)"),
    ("Cabut pipa/timba, kru 5 orang x 2-4 hari", 2.0, 5.3, 10.0,
     "asumsi; upah kru terampil Rp250-500 ribu/hari, UMP Sumsel 2026 Rp3,94 juta/bulan (Katadata)"),
    ("Semen + aditif (sumbat penuh 100-200 m, pipa 4-6 inci)", 2.6, 5.4, 11.4,
     "turunan; volume pi/4*d^2*L + ekses 20-50%, ~0,038 m3/sak, Rp60-90 ribu/sak (Medcom Mar 2026)"),
    ("Sewa pompa semen kecil + mobilisasi", 5.0, 10.0, 20.0,
     "asumsi; turun ~3% per sumur tambahan per kontrak (Raimi dkk. 2021)"),
    ("Potong kepala sumur, pelat penanda, tag GPS/QR", 1.0, 2.0, 3.0, "asumsi"),
    ("Pemulihan tanah tercemar (7,5 / 20 / 60 m3)", 2.3, 15.0, 90.0,
     "turunan; Rp0,3 / 0,75 / 1,5 juta per m3, setara EUR20-80/m3, di bawah rerata Eropa EUR167/m3 (Desrina 2011)"),
    ("Revegetasi / fitoremediasi lahan", 1.0, 3.0, 5.0, "asumsi"),
    ("Pengawasan teknis bersertifikat + pelaporan", 2.0, 5.0, 10.0, "asumsi"),
]
CONTINGENCY = (0.20, 0.25, 0.30)

SOURCES = {
    "anchor_drill_capex": "Modal buka satu sumur ilegal Rp30 juta (Antara, 8 Okt 2022); Rp60 juta di Aceh Timur (Rangkuty dkk. 2024)",
    "anchor_us_plug": "Plugging saja rerata ~USD20.300 (median 14.500), plugging+reklamasi rerata ~USD75.600 (median 52.600) (Raimi dkk. 2021); IIJA rerata USD67.000, median USD35.000 (Raimi & Cilento 2026)",
    "anchor_kkks": "P&A sumur KKKS dengan rig 450 HP: Rp6,06-8,37 miliar (Suhascaryo dkk. 2023)",
    "anchor_emergency": "Satu sumur ilegal menyembur di Batanghari: estimasi Rp3,3 miliar (ideaa.id, 10 Okt 2022, mengutip Pertamina)",
}

# Palet (dataviz skill, slot 1-3, tervalidasi; kontras rendah diatasi label langsung)
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def fmt_id(x, dec=0):
    """Angka gaya Indonesia: titik ribuan, koma desimal."""
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------- 1. biaya
cost_tot = []
for k in range(3):
    base = sum(item[1 + k] for item in COST_ITEMS)
    cost_tot.append(base * (1 + CONTINGENCY[k]))
COST = dict(zip(["Rendah", "Sedang", "Tinggi"], cost_tot))   # Rp juta

with open(os.path.join(OUT, "biaya_penutupan_per_sumur.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["komponen", "rendah_rp_juta", "sedang_rp_juta", "tinggi_rp_juta", "label", "dasar"])
    for it in COST_ITEMS:
        lab = "turunan" if it[4].startswith("turunan") else "asumsi"
        w.writerow([it[0], it[1], it[2], it[3], lab, it[4]])
    w.writerow(["Kontingensi (%)"] + [int(c * 100) for c in CONTINGENCY] + ["asumsi", ""])
    w.writerow(["TOTAL"] + [round(c, 1) for c in cost_tot] + ["turunan", "jumlah komponen x (1+kontingensi)"])
    w.writerow([])
    for k, v in SOURCES.items():
        w.writerow(["pembanding:" + k, "", "", "", "literatur/laporan", v])


# ---------------------------------------------------------------- 2. model per sumur
def annual_prod(q0, D, years):
    """Produksi tahunan (bbl) tahun 1..years, decline eksponensial efektif D."""
    a = -math.log(1 - D) if D > 0 else 0.0
    out = []
    for t in range(1, years + 1):
        if a == 0:
            out.append(365 * q0)
        else:
            out.append(365 * q0 * (math.exp(-a * (t - 1)) - math.exp(-a * t)) / a)
    return out


def required_levy(cost_rp, q0, D, T, r=R_ESCROW):
    """Rp/bbl agar nilai dana di akhir tahun T = biaya."""
    prod = annual_prod(q0, D, T)
    fv_factor = sum(Q * (1 + r) ** (T - t + 0.5) for t, Q in enumerate(prod, start=1))
    return cost_rp / fv_factor


def years_to_fund(cost_rp, q0, D, levy, r=R_ESCROW, max_years=40):
    bal = 0.0
    prod = annual_prod(q0, D, max_years)
    for t, Q in enumerate(prod, start=1):
        bal = bal * (1 + r) + levy * Q * (1 + r) ** 0.5
        if bal >= cost_rp:
            return t
    return None


def icp_rp(icp_usd):
    return icp_usd * KURS


rows = []
for cname, c in COST.items():
    for qname, q in Q_SCEN.items():
        for T in (4, 8, 15):
            L = required_levy(c * 1e6, q, DECLINE, T)
            rows.append([cname, round(c, 1), qname, q, T, round(L),
                         round(100 * L / icp_rp(ICP_LOW), 1), round(100 * L / icp_rp(ICP_HIGH), 1)])
with open(os.path.join(OUT, "pungutan_per_barel_skenario.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["biaya", "biaya_rp_juta", "produksi", "q0_bopd", "horizon_tahun",
                "pungutan_rp_per_bbl", "persen_ICP_65", "persen_ICP_110"])
    w.writerows(rows)

# ---------------------------------------------------------------- FIG 1: pungutan vs produksi
q_grid = np.linspace(0.15, 3.0, 120)
fig, ax = plt.subplots(figsize=(7.2, 4.4))
styles = [(4, C1, "-"), (8, C2, "--"), (15, C3, "-.")]
c_mid = COST["Sedang"] * 1e6
for T, col, ls in styles:
    y = [required_levy(c_mid, q, DECLINE, T) / 1000 for q in q_grid]
    ax.plot(q_grid, y, color=col, lw=2, ls=ls)
    ax.annotate(f"Dana cukup dalam {T} tahun", xy=(q_grid[-1], y[-1]), xytext=(4, 0),
                textcoords="offset points", va="center", color=INK, fontsize=9)
for icp, lab in ((ICP_LOW, "10% ICP saat ICP USD65"), (ICP_HIGH, "10% ICP saat ICP USD110")):
    v = 0.10 * icp_rp(icp) / 1000
    ax.axhline(v, color=INK2, lw=1, ls=(0, (2, 2)))
    ax.text(2.98, v * 1.07, lab + f" = Rp{fmt_id(v)} ribu/bbl", color=INK2, fontsize=8.5, ha="right")
ax.set_yscale("log")
ax.set_ylim(5, 3200)
ax.set_xlim(0.15, 3.0)
ax.set_yticks([5, 10, 20, 50, 100, 200, 500, 1000])
ax.set_yticklabels([fmt_id(v) for v in [5, 10, 20, 50, 100, 200, 500, 1000]])
ax.set_xlabel("Produksi awal per sumur (barel per hari)")
ax.set_ylabel("Pungutan yang dibutuhkan (ribu Rp per barel, skala log)")
ax.set_title("Gambar L1. Pungutan per barel agar biaya penutupan sumur (Rp"
             f"{fmt_id(COST['Sedang'])} juta) terkumpul", loc="left", fontsize=10.5, color=INK)
SCEN_NOTE = {0.25: "rerata nasional\n0,25", 1.2: "168 sumur Muba\n1,2", 2.5: "laporan Muba\n2,5"}
for q, note in SCEN_NOTE.items():
    ax.axvline(q, color=AXIS, lw=0.8, ls=(0, (1, 3)), zorder=0)
    ax.text(q + 0.03, 3000, note, fontsize=7.5, color=INK2, ha="left", va="top",
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt_id(v, 1)))
ax.text(0.0, -0.2, "Turunan. Asumsi: decline 15%/tahun, bunga rekening bersama 4%/tahun, kurs Rp18.400/USD.\n"
        "Garis putus-putus = selisih 80% ICP (dibayar KKKS) dan batas 70% ICP (dibayar ke kelompok masyarakat), Permen ESDM 14/2025 Pasal 22-23.",
        transform=ax.transAxes, fontsize=7.5, color=INK2, va="top")
fig.savefig(os.path.join(OUT, "fig_L1_pungutan_vs_produksi.png"))
plt.close(fig)

# ---------------------------------------------------------------- FIG 2: cakupan dana di batas ekonomi
LEVY_PCT = 0.05
Q_EC = 0.1   # batas ekonomi sumur rakyat, bopd (ASUMSI)


def coverage_at_econ_limit(cost_rp, q0, D, levy, r=R_ESCROW):
    a = -math.log(1 - D)
    t_ec = max(1, math.ceil(math.log(q0 / Q_EC) / a)) if q0 > Q_EC else 1
    prod = annual_prod(q0, D, t_ec)
    fv = sum(levy * Q * (1 + r) ** (t_ec - t + 0.5) for t, Q in enumerate(prod, start=1))
    return 100 * fv / cost_rp, t_ec


labels, cov_low, cov_high, t_ecs = [], [], [], []
for qname, q in Q_SCEN.items():
    labels.append(qname)
    cl, tec = coverage_at_econ_limit(c_mid, q, DECLINE, LEVY_PCT * icp_rp(ICP_LOW))
    ch, _ = coverage_at_econ_limit(c_mid, q, DECLINE, LEVY_PCT * icp_rp(ICP_HIGH))
    cov_low.append(cl); cov_high.append(ch); t_ecs.append(tec)

fig, ax = plt.subplots(figsize=(7.2, 3.9))
x = np.arange(len(labels))
for i, (vals, col, mk, lab) in enumerate(((cov_low, C1, "o", "ICP USD65"), (cov_high, C2, "s", "ICP USD110"))):
    xs = x + (i - 0.5) * 0.22
    ax.scatter(xs, vals, s=70, color=col, marker=mk, edgecolor="white", linewidth=1.5, zorder=3, label=lab)
    for xp, v in zip(xs, vals):
        ax.text(xp + (0.07 if i else -0.07), v, f"{fmt_id(v)}%", ha="left" if i else "right", va="center",
                fontsize=8.5, color=INK)
ax.axhline(100, color=INK, lw=1, ls=(0, (2, 2)))
ax.text(2.45, 112, "100% = biaya tertutup penuh", fontsize=8, color=INK2, ha="right")
ax.set_yscale("log")
ax.set_ylim(10, 5000)
ax.set_yticks([10, 30, 100, 300, 1000, 3000])
ax.set_yticklabels([fmt_id(v) + "%" for v in [10, 30, 100, 300, 1000, 3000]])
ax.set_xlim(-0.6, 2.6)
ax.set_xticks(x)
ax.set_xticklabels([f"{l}\n(umur ~{t} th)" for l, t in zip(labels, t_ecs)])
ax.grid(axis="x", visible=False)
ax.set_ylabel("Dana sumur itu sendiri / biaya (%, log)")
ax.legend(frameon=False, loc="upper left", fontsize=9)
ax.set_title(f"Gambar L2. Cakupan dana per sumur saat sumur habis, pungutan 5% ICP, biaya Rp{fmt_id(COST['Sedang'])} juta",
             loc="left", fontsize=10.5, color=INK)
ax.text(0.0, -0.2, "Turunan. Sumur dianggap habis saat produksi turun ke 0,1 bopd (asumsi). Decline 15%/tahun, bunga 4%/tahun, kurs Rp18.400/USD.\n"
        "Sumur kecil tidak bisa membiayai penutupannya sendiri; surplus sumur besar menutupinya. Inilah alasan dana dikelola bersama (pooled).",
        transform=ax.transAxes, fontsize=7.5, color=INK2, va="top")
fig.savefig(os.path.join(OUT, "fig_L2_cakupan_dana_per_sumur.png"))
plt.close(fig)
yrs_low = [years_to_fund(c_mid, q, DECLINE, LEVY_PCT * icp_rp(ICP_LOW)) for q in Q_SCEN.values()]
yrs_high = [years_to_fund(c_mid, q, DECLINE, LEVY_PCT * icp_rp(ICP_HIGH)) for q in Q_SCEN.values()]

# ---------------------------------------------------------------- FIG 3: liabilitas vs dana vs kerusakan
annual_bbl = NAT_BOPD * 365
coll4_low = LEVY_PCT * icp_rp(ICP_LOW) * annual_bbl * 4 / 1e12
coll4_high = LEVY_PCT * icp_rp(ICP_HIGH) * annual_bbl * 4 / 1e12
nat15 = sum(annual_prod(NAT_BOPD, DECLINE, 15))
coll15_low = LEVY_PCT * icp_rp(ICP_LOW) * nat15 / 1e12
coll15_high = LEVY_PCT * icp_rp(ICP_HIGH) * nat15 / 1e12
liab = {k: v * 1e6 * N_WELLS / 1e12 for k, v in COST.items()}
bars = [
    ("Biaya tutup 45.095 sumur, skenario rendah", liab["Rendah"], C1),
    ("Biaya tutup 45.095 sumur, skenario sedang", liab["Sedang"], C1),
    ("Biaya tutup 45.095 sumur, skenario tinggi", liab["Tinggi"], C1),
    ("Pungutan 5% ICP selama 4 th, ICP USD65", coll4_low, C3),
    ("Pungutan 5% ICP selama 4 th, ICP USD110", coll4_high, C3),
    ("Pungutan 5% ICP selama 15 th, ICP USD65", coll15_low, C3),
    ("Pungutan 5% ICP selama 15 th, ICP USD110", coll15_high, C3),
    ("Kerugian lingkungan illegal drilling Muba (Walhi)", MUBA_DAMAGE_T, C2),
]
fig, ax = plt.subplots(figsize=(7.2, 4.4))
ypos = np.arange(len(bars))[::-1]
for yp, (lab, v, col) in zip(ypos, bars):
    ax.barh(yp, v, 0.62, color=col, edgecolor="white", linewidth=1.5)
    ax.text(v + 0.12, yp, f"Rp{fmt_id(v, 1)} T", va="center", fontsize=9, color=INK)
ax.set_yticks(ypos)
ax.set_yticklabels([b[0] for b in bars], fontsize=8.8)
ax.set_xlabel("Rp triliun")
ax.grid(axis="y", visible=False)
ax.set_xlim(0, max(b[1] for b in bars) * 1.2)
ax.set_title("Gambar L3. Liabilitas penutupan vs dana yang bisa dikumpulkan vs biaya membiarkan",
             loc="left", fontsize=10.5, color=INK)
ax.text(0.0, -0.2, "Biaya tutup dan pungutan: turunan (produksi nasional 10.000 bopd, decline 15%/tahun untuk 15 th, kurs Rp18.400/USD, tanpa bunga).\n"
        "Kerugian lingkungan: laporan Walhi Sumsel via Mongabay (6 Sep 2024), berbeda cakupan; dipakai sebagai pembanding orde besaran.",
        transform=ax.transAxes, fontsize=7.5, color=INK2, va="top")
fig.savefig(os.path.join(OUT, "fig_L3_liabilitas_vs_dana.png"))
plt.close(fig)

# ---------------------------------------------------------------- FIG 4: tornado sensitivitas
T_BASE, q_base = 8, 1.2
base = required_levy(c_mid, q_base, DECLINE, T_BASE)
sens = [
    ("Biaya per sumur (Rp{}-{} juta)".format(fmt_id(COST["Rendah"]), fmt_id(COST["Tinggi"])),
     required_levy(COST["Rendah"] * 1e6, q_base, DECLINE, T_BASE),
     required_levy(COST["Tinggi"] * 1e6, q_base, DECLINE, T_BASE)),
    ("Produksi awal (2,5 - 0,25 bopd)",
     required_levy(c_mid, 2.5, DECLINE, T_BASE), required_levy(c_mid, 0.25, DECLINE, T_BASE)),
    ("Decline per tahun (5% - 30%)",
     required_levy(c_mid, q_base, 0.05, T_BASE), required_levy(c_mid, q_base, 0.30, T_BASE)),
    ("Horizon (15 - 4 tahun)",
     required_levy(c_mid, q_base, DECLINE, 15), required_levy(c_mid, q_base, DECLINE, 4)),
    ("Bunga rekening (6% - 0%)",
     required_levy(c_mid, q_base, DECLINE, T_BASE, r=0.06), required_levy(c_mid, q_base, DECLINE, T_BASE, r=0.0)),
]
sens.sort(key=lambda s: abs(s[2] - s[1]))
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for i, (lab, lo, hi) in enumerate(sens):
    ax.barh(i, (lo - base) / 1000, 0.55, left=base / 1000, color=C1, edgecolor="white", linewidth=1.5)
    ax.barh(i, (hi - base) / 1000, 0.55, left=base / 1000, color=C2, edgecolor="white", linewidth=1.5)
    ax.text(lo / 1000 - 3, i, fmt_id(lo / 1000), ha="right", va="center", fontsize=8.5, color=INK)
    ax.text(hi / 1000 + 3, i, fmt_id(hi / 1000), ha="left", va="center", fontsize=8.5, color=INK)
ax.axvline(base / 1000, color=INK, lw=1)
ax.set_yticks(range(len(sens)))
ax.set_yticklabels([s[0] for s in sens], fontsize=8.8)
ax.grid(axis="y", visible=False)
ax.set_xlabel("Pungutan yang dibutuhkan (ribu Rp per barel)")
xmax = max(s[2] for s in sens) / 1000
ax.set_xlim(0, xmax * 1.15)
ax.set_title(f"Gambar L4. Sensitivitas pungutan (basis Rp{fmt_id(base / 1000)} ribu/bbl)", loc="left",
             fontsize=10.5, color=INK)
ax.text(0.0, -0.2, f"Turunan. Basis: biaya Rp{fmt_id(COST['Sedang'])} juta, 1,2 bopd, decline 15%, horizon 8 tahun, bunga 4%.\n"
        "Biru = nilai parameter yang menurunkan pungutan, oranye = yang menaikkan.",
        transform=ax.transAxes, fontsize=7.5, color=INK2, va="top")
fig.savefig(os.path.join(OUT, "fig_L4_sensitivitas.png"))
plt.close(fig)

# ---------------------------------------------------------------- ringkasan
summary = {
    "biaya_per_sumur_rp_juta": {k: round(v, 1) for k, v in COST.items()},
    "liabilitas_45095_sumur_rp_triliun": {k: round(v, 2) for k, v in liab.items()},
    "pungutan_5pct_icp_rp_per_bbl": {"ICP65": round(0.05 * icp_rp(ICP_LOW)), "ICP110": round(0.05 * icp_rp(ICP_HIGH))},
    "selisih_10pct_icp_rp_per_bbl": {"ICP65": round(0.10 * icp_rp(ICP_LOW)), "ICP110": round(0.10 * icp_rp(ICP_HIGH))},
    "dana_4th_5pct_icp_rp_triliun": {"ICP65": round(coll4_low, 2), "ICP110": round(coll4_high, 2)},
    "dana_15th_5pct_icp_rp_triliun": {"ICP65": round(coll15_low, 2), "ICP110": round(coll15_high, 2)},
    "cakupan_di_batas_ekonomi_persen": {"ICP65": dict(zip(labels, [round(v) for v in cov_low])),
                                        "ICP110": dict(zip(labels, [round(v) for v in cov_high])),
                                        "umur_tahun": dict(zip(labels, t_ecs))},
    "tahun_sampai_cukup_5pct": {"ICP65": dict(zip(labels, yrs_low)), "ICP110": dict(zip(labels, yrs_high))},
    "tornado_basis_rp_per_bbl": round(base),
    "tornado": [(s[0], round(s[1]), round(s[2])) for s in sens],
    "pendapatan_80pct_icp_per_tahun_rp_triliun": {
        "ICP65": round(0.8 * icp_rp(ICP_LOW) * annual_bbl / 1e12, 2),
        "ICP110": round(0.8 * icp_rp(ICP_HIGH) * annual_bbl / 1e12, 2)},
}
import json
with open(os.path.join(OUT, "ringkasan_model.json"), "w") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
print(json.dumps(summary, indent=2, ensure_ascii=False))
for r_ in rows:
    print(r_)
