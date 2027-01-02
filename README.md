# Sumur Lunas

Purwarupa untuk mencoba satu ide: tabungan penutupan sumur minyak rakyat dikumpulkan sedikit demi sedikit dari setiap barel, dan catatan tiap sumur dipakai untuk mengambil keputusan.

Halaman: https://revanzaraffy17-lab.github.io/sumur-lunas/

Menggulir di permukaan memajukan tahun sampai minyaknya habis. Setelah itu, menggulir berarti turun ke dalam sumur sampai 150 meter.

| Bagian | Yang bisa dicoba |
| --- | --- |
| Permukaan | Timba satu sumur sampai habis dengan menggulir atau menahan tombol, dengan atau tanpa menabung |
| Semua sumur | Lihat 45.095 sumur sebagai titik, lalu lihat kapan masing-masing harus ditutup menurut model |
| Paspor satu sumur | Ubah produksi dan biaya, lalu salin tautannya, pindai kode QR-nya, atau cetak |
| Tarif kabupaten | Seret tarif tiap tahun, lalu bandingkan dengan aturan Tangga Lunas |
| Antrean penutupan | Pilih sendiri sumur yang ditutup dulu, lalu bandingkan dengan pilihan paspor. Bisa memakai data CSV sendiri |
| Daftar audit | Tebak enam laporan yang dipotong, lalu buka jawabannya |
| Tutup | Ikuti enam langkah penutupan dan nota biayanya, lalu pompa semen sampai ke permukaan |

Data CSV dibaca di perangkat pengunjung dan tidak dikirim ke mana pun. Kolomnya: `id`, `jarak` (meter), `emisi` (gram metana per jam), `kondisi` (baik, retak, terbuka, bocor), dan `biaya` (juta rupiah).

Bagian antrean dan audit memakai 60 sumur buatan. Tidak ada data sumur nyata di sini.

## Isi folder

- `index.html`: halaman jadi, cukup dibuka di peramban
- `sumber-halaman/`: kode asal halaman. Rakit ulang dengan `python3 build_html.py`
- `model/`: simulasi Python (butuh `numpy` dan `matplotlib`)
- `hasil/`: keluaran simulasi

## Menjalankan simulasi

```
python3 model/monte_carlo_tarif_adaptif.py hasil
python3 model/uji_antrean_2029.py hasil
python3 model/uji_audit_laporan.py hasil
python3 model/uji_pembanding_skema.py hasil
python3 model/uji_kepekaan_produksi.py hasil
python3 model/uji_masuk_bertahap.py hasil
python3 model/uji_peta_jalan.py hasil
python3 model/uji_kapasitas_kru.py hasil
python3 model/uji_kabupaten_dan_sumur_sulit.py hasil
python3 model/cek_silang_program_nyata.py hasil
python3 model/uji_tutup_dulu.py hasil
```

Benih acak dikunci, jadi hasilnya selalu sama.

`uji_pembanding_skema.py` memasang tarif skema lain (Texas, Louisiana, Ohio, dan usulan Purvis & Boettner 2025) pada sumur yang sama. `uji_kepekaan_produksi.py` menunjukkan apa yang terjadi pada enam tingkat produksi per sumur, dari 0,14 sampai 1,2 barel per hari. `uji_masuk_bertahap.py` menguji pungutan yang mulai bertahap dan sumur yang lebih dalam. `uji_peta_jalan.py` menghitung semua uji utama menurut peta jalan (126 sumur memungut pada 2027, semua kabupaten sejak 2028), termasuk talangan pada seluruh rentang biaya, sumur yang berbiaya dua kali lipat karena anulusnya tidak disemen, dan peluang menurut kelompok biaya rerata (`hasil/peta_jalan_kelompok_biaya.csv`). `uji_kapasitas_kru.py` menghitung berapa cepat semua sumur tertutup bila jumlah kru tumbuh sampai 250. `uji_tutup_dulu.py` memisahkan biaya menutup sumur dari biaya memulihkan tanah lama, lalu membandingkan peluang dana bila pungutan menanggung keduanya atau penutupan saja (`hasil/tutup_dulu.csv`). Halaman purwarupa masih memakai satu tagihan gabungan, rata-rata Rp59,6 juta per sumur. `uji_kabupaten_dan_sumur_sulit.py` menguji dana yang dikelola terpisah per kabupaten dan sumur yang jauh lebih mahal ditutup.

Data produksi per sumur belum terbuka untuk umum, jadi hasil utama dibaca pada dua skenario: rendah (0,275 barel per hari) dan setara Musi Banyuasin 2022 (0,645). Skenario kedua dijalankan dengan menambah angkanya:

```
python3 model/uji_pembanding_skema.py hasil 0.645
python3 model/uji_antrean_2029.py hasil 0.645
```

## Yang perlu diingat

Biaya, sebaran produksi, dan bobot antrean sebagian masih asumsi. Pakai angkanya untuk membandingkan aturan, bukan untuk menaksir satu sumur tertentu. Deteksi laporan janggal juga tidak bisa menemukan laporan yang sudah dipotong sejak awal.

Alasan di balik tampilannya ada di `DESIGN.md`.

Kode berlisensi MIT. Huruf: Sofia Sans dan Londrina Solid (SIL OFL, lihat `sumber-halaman/OFL-SofiaSans.txt` dan `sumber-halaman/OFL-LondrinaSolid.txt`). Pustaka kode QR: QR Code for JavaScript oleh Kazuhiko Arase (MIT).
