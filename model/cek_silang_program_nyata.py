"""Cek silang biaya penutupan dengan program pemerintah Kansas, Kentucky, dan Tennessee 2018-2023.

Jumlah sumur dan belanja: IOGCC (2021), Tabel 7; IOGCC (2024), Tabel 4A dan 4B (dana negara bagian)
dan Tabel 5 (dana federal), sudah termasuk pemulihan lokasi dasar. Keluaran TURUNAN. Belanja Tennessee 2018 tidak dilaporkan,
sehingga 33 sumurnya tidak dihitung.

Jalankan: python3 cek_silang_program_nyata.py <folder_output>
"""
import csv, math, os, sys

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IHK = {2018: 251.107, 2019: 255.657, 2020: 258.811, 2021: 270.970, 2022: 292.655, 2023: 304.702}
IHK_KINI = 336.040                      # November 2026
KURS, PPP = 18_400, 4_748               # rupiah per USD; rupiah per dolar internasional (Bank Dunia, 2024)
KOMPONEN = {"survei": 2.0, "cabut pipa": 5.3, "semen": 5.4, "pompa": 10.0, "pelat dan tag": 2.0,
            "tanah": 15.0, "revegetasi": 3.0, "pengawasan": 5.0}
HARGA_DUNIA = ("survei", "semen", "pompa", "pelat dan tag")
PORSI_RP = sum(KOMPONEN[k] for k in HARGA_DUNIA) / sum(KOMPONEN.values())
# Porsi yang sama dalam biaya AS: komponen lokal di sana KURS/PPP kali lebih mahal (anggapan kuantitas kerja sama)
PORSI = PORSI_RP / (PORSI_RP + (1 - PORSI_RP) * KURS / PPP)
# Koefisien kedalaman Raimi dkk. (2021): +0,20 pada log biaya per 1.000 kaki; 1.126 kaki (Kentucky) ke 150 m
DALAM = math.exp(-0.20 * (1126 - 150 / 0.3048) / 1000)
DATA = {
    "Kansas": {2018: (168, 773_762), 2019: (137, 755_943), 2020: (161, 556_246),
               2021: (342, 2_305_922), 2022: (281, 1_980_824), 2023: (93, 1_224_275)},
    "Kentucky": {2018: (9, 33_000), 2019: (66, 298_000), 2020: (298, 1_291_000),
                 2021: (116, 968_997), 2022: (85, 421_875), 2023: (15, 462_711)},
    "Tennessee": {2019: (77, 213_505), 2020: (66, 131_000), 2021: (3, 8_925), 2022: (24, 94_348), 2023: (23, 79_902)},
}
FEDERAL = {
    "Kansas, dana federal": {2023: (1_914, 20_118_735)},
    "Kentucky, dana federal": {2022: (193, 3_427_710), 2023: (442, 16_221_257)},
}


def baris(nama, isi):
    n = sum(a for a, _ in isi)
    usd = sum(b for _, b in isi)
    riil = sum(b * IHK_KINI / IHK[y] for y, (_, b) in zip(tahun[nama], isi)) / n
    kurs, ppp = riil * KURS / 1e6, riil * PPP / 1e6
    return [nama, n, usd, round(usd / n), round(riil), round(ppp * DALAM, 1),
            round((ppp + PORSI * (kurs - ppp)) * DALAM, 1), round(kurs * DALAM, 1), "turunan"]


tahun = {k: list(v) for k, v in DATA.items()}
tahun["Gabungan"] = [y for v in DATA.values() for y in v]
hasil = [baris(k, list(v.values())) for k, v in DATA.items()]
hasil.append(baris("Gabungan", [x for v in DATA.values() for x in v.values()]))
tahun |= {k: list(v) for k, v in FEDERAL.items()}
hasil += [baris(k, list(v.values())) for k, v in FEDERAL.items()]
SEMUA = list(DATA.values()) + list(FEDERAL.values())
tahun["Semua dana"] = [y for v in SEMUA for y in v]
hasil.append(baris("Semua dana", [x for v in SEMUA for x in v.values()]))


if __name__ == "__main__":
    kepala = ["program", "sumur", "belanja_usd", "usd_per_sumur", "usd_2026_per_sumur", "rp_juta_semua_harga_lokal",
              "rp_juta_campuran", "rp_juta_semua_harga_dunia", "label"]
    with open(os.path.join(OUT, "cek_silang_program_nyata.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([kepala] + hasil)
    print(f"porsi harga dunia {PORSI_RP:.3f} (anggaran rupiah), {PORSI:.3f} (biaya AS); koreksi kedalaman {DALAM:.3f}")
    for h in hasil:
        print(h)
    r23 = sum(DATA[k][2023][1] for k in DATA) / sum(DATA[k][2023][0] for k in DATA) * IHK_KINI / IHK[2023]
    print("dana negara bagian 2023:", round(r23 * (PPP + PORSI * (KURS - PPP)) * DALAM / 1e6, 1))
    print("uji kepekaan, porsi 41%:", [round((h[5] + PORSI_RP * (h[7] - h[5])), 1) for h in hasil if h[0] in ("Gabungan", "Semua dana")])
