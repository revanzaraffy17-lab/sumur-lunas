"""Uji kepekaan rerata produksi per sumur. Keluaran TURUNAN.

Menjalankan monte_carlo_tarif_adaptif.py apa adanya; hanya rerata produksi per sumur yang
dikalikan. Benih acak dan aturan lain tidak diubah. Satu tingkat produksi = satu proses,
jadi enam tingkat berjalan bersamaan.
Jalankan: python3 uji_kepekaan_produksi.py <folder_output>
"""
import contextlib, csv, io, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monte_carlo_tarif_adaptif.py")
ASLI = "mean_q = rng.uniform(0.22, 0.33)"
# rerata bph per sumur: nilai dasar model 0,275
TINGKAT = [
    (0.1375, "separuh produksi dasar"),
    (0.206, "tiga perempat produksi dasar"),
    (0.275, "dasar: 10.000-15.000 bph dibagi 45.095 sumur"),
    (0.4435, "20.000 bph (SKK Migas, Juni 2026) dibagi 45.095 sumur"),
    (0.645, "Musi Banyuasin 2022: 5.000 bph dari 7.754 sumur"),
    (1.19, "168 sumur kontrak pertama: 200 bph"),
]


def hitung(q):
    src = open(SRC, encoding="utf-8").read()
    assert src.count(ASLI) == 1
    src = src.replace(ASLI, f"{ASLI} * {q / 0.275}")
    # catat porsi sumur warisan, liabilitas masa depan, dan sumur yang berhenti pada akhir 2029
    src = src.replace("    mean_costs[i] = mean_cost\n", "    mean_costs[i] = mean_cost\n    CATAT.append((legacy.mean(), close_year.sum() / 1e12, (fail & (t_ec > 3)).sum() * SCALE))\n")
    g = {"__name__": "x", "CATAT": []}
    sys.argv = ["x", tempfile.mkdtemp()]
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, "mc", "exec"), g)
    c, tl, ok, w = np.array(g["CATAT"]), g["rec"]["TL"], g["low_cost"], g["legacy_T"]
    med = lambda x: round(float(np.median(x)), 3)
    return [*[round(float(np.percentile(c[:, 0], p)), 3) for p in (10, 50, 90)], med(w), med(c[:, 1]), med(w[ok]),
            round(float(tl["no_def"].mean()), 3), round(float(tl["no_def"][ok].mean()), 3),
            med(np.minimum(tl["coverage"], 1)), med(tl["rl_y4"]), med(tl["rl_y4"][ok]),
            round(float((tl["rl_y4"][ok] >= .15).mean()), 3), med(tl["bal_end"]), med(tl["bal_end"][ok]),
            round(float(np.mean(g["rec"]["T5"]["no_def"])), 3), round(float(np.mean(g["rec"]["T8"]["no_def"])), 3),
            round(float(np.median(c[:, 2]))), med(w + c[:, 1])]


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as ex:
        hasil = list(ex.map(hitung, [q for q, _ in TINGKAT]))
    kepala = ["rerata_bph", "dasar", "porsi_warisan_P10", "porsi_warisan_P50", "porsi_warisan_P90", "warisan_rp_T_P50",
              "masa_depan_rp_T_P50", "warisan_le60_rp_T_P50", "tanpa_defisit_semua", "tanpa_defisit_le60",
              "porsi_terbayar_P50", "rasio_lunas_2029_P50", "rasio_lunas_2029_le60_P50", "peluang_rl15_le60",
              "saldo_akhir_rp_T_P50", "saldo_akhir_le60_rp_T_P50", "T5_tanpa_defisit", "T8_tanpa_defisit",
              "sumur_berhenti_2029_P50", "jumlah_liabilitas_rp_T_P50", "label"]
    with open(os.path.join(OUT, "kepekaan_produksi.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(kepala)
        for (q, d), h in zip(TINGKAT, hasil):
            w.writerow([q, d, *h, "turunan"])
            print(q, dict(zip(kepala[2:], h)))
