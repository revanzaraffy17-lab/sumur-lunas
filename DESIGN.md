# Desain halaman Sumur Lunas

**Gagasan utama:** halaman ini adalah sebuah sumur. Menggulir di permukaan memajukan tahun sampai minyaknya habis. Setelah itu, menggulir berarti turun sampai 150 meter. Di dasar, pengunjung memompa semen dan sumurnya tertutup dari bawah ke atas.

**Pembaca:** juri dan orang umum yang punya waktu dua sampai lima menit, sering lewat ponsel setelah memindai kode QR.

## Aturan pokok

1. Gulir selalu menggerakkan sesuatu yang berarti: tahun, kedalaman, atau langkah kerja. Tidak ada elemen yang sekadar muncul dari bawah.
2. Pengunjung mencoba dulu, baru melihat jawabannya.
3. Angka datang dari `model.js` atau folder `hasil/`. Tidak ada angka hiasan.
4. Kendali rinci disimpan di "Ubah asumsi lain".

## Warna: dua yang serasi, satu yang tidak

| Nama | Nilai | Peran |
| --- | --- | --- |
| Hijau tua | `#0f3a2b` | Teks, gambar, garis |
| Hijau pucuk | `#d6e8a3` | Langit dan bidang terang |
| Merah jambu | `#ff66a3` | Hanya untuk yang bisa diklik, digeser, atau dibuka |

Warna lain adalah campuran kedua hijau itu. Latar makin pekat seiring kedalaman. Merah jambu tidak pernah dipakai untuk hiasan, jadi pengunjung bisa menebak apa yang bisa disentuh tanpa petunjuk. Di latar terang, tombol merah jambu selalu diberi garis tepi hijau tua supaya batasnya jelas.

Saldo minus memakai arsiran, bukan warna merah. Kondisi sumur dibaca dari bentuk: utuh, retak, berlubang, dan menyembur.

## Gambar

Gayanya cetak cukil dua tinta: bidang gelap, tepi yang tidak rata, dan goresan pahat runcing. Semuanya digambar kode di `app.js` (`potong`, `balok`, `pahat`), bukan gambar stok. Pola tanah juga goresan pahat yang berganti di tiap lapisan.

## Huruf

Londrina Solid Black untuk judul dan angka besar. Bentuknya diambil dari huruf cat tangan di jalanan, cocok dengan garis cukil. Sofia Sans 400 dan 700 untuk teks, dengan angka selebar sama. Keduanya ditanam di halaman, jadi tidak ada permintaan ke server lain.

## Gerak saat digulir

| Adegan | Yang terjadi |
| --- | --- |
| Permukaan | Tahun berjalan, timba naik turun, tangki terisi, matahari turun, sumur tetangga tertutup |
| Semua sumur | 4.510 titik jatuh, lalu berbaris menurut tahun tutup |
| Paspor | Lembar kanan buku terbuka |
| Audit | Garis laporan tergambar |
| Tutup | Enam langkah penutupan, dengan nota yang bertambah |

Posisi gulir adalah satu-satunya penggerak, jadi semua adegan bisa dimundurkan. Pengaturan "kurangi gerakan" di perangkat dihormati: timba dan gas diam, buku langsung terbuka.

## Aksesibilitas

Semua kendali bisa dijalankan dengan papan ketik. Kondisi sumur juga tertulis di keterangan dan tabel.

## Acuan yang dipelajari

- [The Deep Sea](https://neal.fun/deep-sea/), Neal Agarwal: gulir sebagai kedalaman
- [Are Pop Lyrics Getting More Repetitive?](https://pudding.cool/2017/05/song-repetition/), The Pudding: gambar menempel, teks yang bergerak
- [Life Inside the Forbidden City](https://multimedia.scmp.com/culture/article/2154046/forbidden-city/life/chapter_01.html), SCMP: gambar tangan yang dibuka lapis demi lapis
- [Bussed Out](https://www.theguardian.com/us-news/ng-interactive/2017/dec/20/bussed-out-america-moves-homeless-people-country-study), The Guardian: bergantian antara satu kisah dan seluruh data
- The Evolution of Trust, Nicky Case: belajar lewat bermain

Beberapa di antaranya dipelajari lewat [ulasan tekniknya](https://dappasol.com/guides/scrollytelling-website-examples/). Yang diambil adalah polanya. Gambar, teks, dan kode di sini dibuat sendiri.
