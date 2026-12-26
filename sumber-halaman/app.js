{
const $ = id => document.getElementById(id);
const nf = (x, d = 0) => new Intl.NumberFormat('id-ID', { minimumFractionDigits: d, maximumFractionDigits: d }).format(x);
const juta = x => 'Rp' + nf(x / 1e6, 1) + ' juta';
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const diam = matchMedia('(prefers-reduced-motion: reduce)').matches;
const angka = (id, d) => { const el = $(id), v = parseFloat(el.value); return isFinite(v) ? clamp(v, +el.min, +el.max) : d; };

/* ------------------------------------------------------------ alat gambar */
function skala(lo, hi, n) {
  const raw = Math.max(hi - lo, 1e-9) / n, p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p;
  const step = (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p;
  return { lo: Math.floor(lo / step + 1e-9) * step, hi: Math.ceil(hi / step - 1e-9) * step, step };
}
function ukur(svg) { const W = svg.clientWidth || 600, H = svg.clientHeight || 240; svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); return [W, H]; }
const garis = (x1, y1, x2, y2, a) => '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" ' + (a || 'stroke="currentColor" stroke-opacity=".28"') + '/>';
const teks = (x, y, s, a) => '<text x="' + x + '" y="' + y + '" ' + (a || '') + '>' + s + '</text>';
const tip = $('tip');
function tampilTip(html, x, y) {
  tip.innerHTML = html; tip.hidden = false;
  const r = tip.getBoundingClientRect();
  tip.style.left = clamp(x + 16, 6, innerWidth - r.width - 6) + 'px';
  tip.style.top = (y - r.height - 14 < 48 ? y + 18 : y - r.height - 14) + 'px';
}
const tutupTip = () => { tip.hidden = true; };
addEventListener('scroll', tutupTip, { passive: true });

/* ------------------------------------------------------------ satu sumur: dipakai menara dan paspor */
const W1 = { q0: 1.2, D: 15, icp: 90, kurs: 18400, cost: 59.6, tarif: 5, serah: 100, r: 4, qec: 0.1, id: 'MUBA-0168', cicil: true, t: 0, tutup: false };
const hitung = () => SL.sumur({ q0: W1.q0, D: W1.D / 100, icp: W1.icp, kurs: W1.kurs, cost: W1.cost, tarif: W1.tarif / 100, r: W1.r / 100, qec: W1.qec, serah: W1.serah / 100 });
let R1 = hitung();
const saldoPada = t => {
  const i = Math.floor(t), a = i > 0 ? R1.rows[Math.min(i, R1.tec) - 1].S : 0, b = i < R1.tec ? R1.rows[i].S : a;
  return a + (b - a) * (t - i);
};
const lajuPada = t => W1.q0 * Math.pow(1 - W1.D / 100, t);

/* ------------------------------------------------------------ alat cukil: tepi tidak rata, seperti cetakan papan */
const TUA = '#0f3a2b', PUCUK = '#d6e8a3', JAMBU = '#ff66a3', KERTAS = '#f1f7dc', PEKAT = '#0b2a20', TENGAH = '#5f9c63', MUDA = '#a9cf83';
function benih(a) { return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const acak = benih(2027), goyang = j => (acak() - .5) * 2 * j;
function potong(pts, j = 1.6, langkah = 26, tutup = true) {
  let d = '';
  const n = pts.length, akhirnya = tutup ? n : n - 1;
  for (let i = 0; i < akhirnya; i++) {
    const [x1, y1] = pts[i], [x2, y2] = pts[(i + 1) % n], m = Math.max(1, Math.round(Math.hypot(x2 - x1, y2 - y1) / langkah));
    for (let k = 0; k < m; k++) { const f = k / m; d += (d ? 'L' : 'M') + (x1 + (x2 - x1) * f + goyang(j)).toFixed(1) + ' ' + (y1 + (y2 - y1) * f + goyang(j)).toFixed(1); }
  }
  return d + (tutup ? 'z' : 'L' + pts[n - 1].join(' '));
}
const bidang = (pts, isi, j, l) => '<path d="' + potong(pts, j, l) + '" fill="' + isi + '"/>';
function balok(x1, y1, x2, y2, w, isi, j = 1.2) {
  const a = Math.atan2(y2 - y1, x2 - x1), sx = Math.sin(a) * w / 2, sy = -Math.cos(a) * w / 2;
  return bidang([[x1 + sx, y1 + sy], [x2 + sx, y2 + sy], [x2 - sx, y2 - sy], [x1 - sx, y1 - sy]], isi, j, 30);
}
/* satu goresan pahat: runcing di kedua ujung */
function pahat(x, y, p, sudut, w) {
  const c = Math.cos(sudut), s = Math.sin(sudut), t = .35 + acak() * .3, q = (a, b) => (x + a * c - b * s).toFixed(1) + ' ' + (y + a * s + b * c).toFixed(1);
  return 'M' + q(0, 0) + 'Q' + q(p * t, -w) + ' ' + q(p, 0) + 'Q' + q(p * t, w) + ' ' + q(0, 0) + 'z';
}
const satu = (d, isi) => '<path d="' + d + '" fill="' + isi + '"/>';

/* langit bergores, matahari, bukit */
{
  const mx = 1130, my = 150; let d = '';
  for (let r = 96, k = 0; r < 1250; r += 46, k++) {
    const n = Math.round(r * 2.1 / 30);
    for (let i = 0; i < n; i++) {
      const a = Math.PI * 2 * (i + (k % 2) / 2) / n + goyang(.02), x = mx + Math.cos(a) * r, y = my + Math.sin(a) * r;
      if (y > 640 || y < -20 || x < -20 || x > 1420) continue;
      d += pahat(x, y, 28 + acak() * 22, a, 2.3 + r / 600);
    }
  }
  const bukit = (dasar, isi, gores, k) => {
    const yy = x => dasar - 46 * Math.sin(x / 210 + k) - 26 * Math.sin(x / 91 + k * 2.3), p = [[-60, 760]];
    for (let x = -60; x <= 1460; x += 30) p.push([x, yy(x)]);
    p.push([1460, 760]); let g = '';
    for (let j = 0; j < 8; j++) for (let x = -40 + (j % 2) * 26; x < 1440; x += 52 + goyang(8)) g += pahat(x, yy(x) + 16 + j * 19 + goyang(3), 26 + acak() * 16, Math.atan((yy(x + 20) - yy(x)) / 20), 2.4);
    return bidang(p, isi, 1.5, 40) + satu(g, gores);
  };
  $('langit').innerHTML = satu(d, '#c3da8c') + '<g id="matahari">' + bidang(Array.from({ length: 30 }, (_, i) => [mx + 62 * Math.cos(i * .2094), my + 62 * Math.sin(i * .2094)]), KERTAS, 1.6, 40) + '</g>' +
    '<g id="bukit1">' + bukit(505, MUDA, PUCUK, 1.2) + '</g><g id="bukit2">' + bukit(585, TENGAH, MUDA, 3.9) + '</g>';
}

function pelepah(x, y, a, L, turun, w) {
  /* satu pelepah sawit: punggung mulus, sisi bawah bergerigi */
  const atas = [], bawah = [], n = 9;
  for (let i = 0; i <= n; i++) {
    const f = i / n, px = x + Math.cos(a) * L * f, py = y + Math.sin(a) * L * f + turun * f * f;
    atas.push([px, py - w * .25 * Math.sin(f * 3)]);
    if (i < n) { const g = (i + .5) / n, h = w * (1 - g * .55); bawah.push([px, py + w * .28], [x + Math.cos(a) * L * g - Math.sign(Math.cos(a)) * 2, y + Math.sin(a) * L * g + turun * g * g + h + acak() * 5]); }
  }
  return potong(atas.concat(bawah.reverse()), .5, 60);
}
function sawit(x, y, h, s, isi, terang) {
  let g = bidang([[x - 7 * s, y], [x - 4 * s + goyang(2), y - h * .5], [x - 5 * s, y - h], [x + 6 * s, y - h], [x + 5 * s, y - h * .5], [x + 8 * s, y]], isi, 1, 20), d = '', c = '';
  for (let k = 0; k < 6; k++) c += pahat(x - 5 * s, y - h * (.12 + k * .14), 10 * s, -.5, 1.4);
  [-2.95, -2.6, -2.2, -1.75, -1.35, -.95, -.55, -.2].forEach((a, i) => { d += pelepah(x, y - h, a, (74 + (i % 3) * 9) * s, (64 - Math.abs(Math.sin(a)) * 22) * s, 22 * s); });
  return '<g>' + g + satu(c, terang) + satu(d, isi) + '</g>';
}

/* desa: rumah panggung, sawit, sumur tetangga, tangki tabungan */
const TET = [1015, 925, 838, 748, 655, 560, 468], TANAH = 596, TK = { x: 1120, w: 210, atas: 170, garis: 235, dasar: 578 };
function tripod(x, y, h) {
  const s = h / 130;
  return balok(x, y - h, x - 34 * s, y, 9 * s, TUA) + balok(x, y - h, x + 34 * s, y, 9 * s, TUA) + balok(x + 1, y - h + 4, x + 3 * s, y, 7 * s, TUA) + balok(x - 21 * s, y - 50 * s, x + 21 * s, y - 50 * s, 6 * s, TUA) + bidang([[x - 9 * s, y - 12], [x + 11 * s, y - 12], [x + 11 * s, y + 2], [x - 9 * s, y + 2]], TUA, .6);
}
function rumah(x, y, s) {
  const p = (a, b) => [x + a * s, y + b * s]; let g = '', d = '';
  [6, 34, 78, 108].forEach(a => { g += balok(...p(a, 0), ...p(a, -48), 7 * s, TUA); });
  g += bidang([p(-4, -44), p(120, -44), p(116, -106), p(0, -106)], TUA, 1.2) + bidang([p(-24, -100), p(22, -152), p(98, -152), p(140, -100)], TUA, 1.4);
  for (let i = 0; i < 5; i++) d += pahat(...p(4, -56 - i * 9), 30 * s, 0, 1.6 * s) + pahat(...p(80, -56 - i * 9), 32 * s, 0, 1.6 * s);
  for (let r = 0; r < 4; r++) for (let i = 0; i < 6; i++) d += pahat(...p(-8 + r * 11 + i * (24 - r * 2.4), -106 - r * 11.5), 15 * s, 0, 1.7 * s);
  return g + satu(d, PUCUK) + bidang([p(44, -46), p(66, -46), p(66, -90), p(44, -90)], PUCUK, .8) + balok(...p(55, -44), ...p(30, 0), 4 * s, TUA) + balok(...p(66, -44), ...p(42, 0), 4 * s, TUA) + [10, 20, 30].map(k => balok(...p(52 - k * .55, -44 + k * 1.1), ...p(64 - k * .55, -44 + k * 1.1), 3 * s, TUA)).join('');
}
{
  const T = TK, L = T.x, R = T.x + T.w; let g = '';
  g += '<g id="pohon">' + [[395, 118, .9], [612, 96, .7], [702, 134, .95], [884, 104, .75], [980, 150, 1.05], [1382, 176, 1.2]].map(a => sawit(a[0], TANAH, a[1], a[2], '#2c6b4e', MUDA)).join('') + '</g>';
  g += rumah(190, TANAH, 1.12) + sawit(150, TANAH, 170, 1.15, TUA, TENGAH);
  TET.forEach((x, i) => {
    const h = 128 - (i % 3) * 16;
    g += '<g id="tb' + i + '">' + tripod(x, TANAH, h) + '</g><g id="tl' + i + '" style="display:none">' + balok(x, TANAH, x, TANAH - 58, 8, TUA) + bidang([[x - 34, TANAH - 106], [x + 34, TANAH - 106], [x + 34, TANAH - 54], [x - 34, TANAH - 54]], TUA, 1.2) + satu(potong([[x - 17, TANAH - 82], [x - 5, TANAH - 69], [x + 19, TANAH - 95], [x + 15, TANAH - 99], [x - 5, TANAH - 78], [x - 13, TANAH - 87]], .4), KERTAS) + '</g>';
  });
  /* tangki */
  g += [L + 14, L + 70, L + 138, R - 14].map(x => balok(x, TANAH, x, T.dasar - 4, 13, TUA)).join('');
  g += bidang([[L - 8, T.atas - 4], [R + 8, T.atas - 4], [R + 8, T.dasar + 6], [L - 8, T.dasar + 6]], TUA, 1.6);
  g += '<rect x="' + (L + 2) + '" y="' + (T.atas + 6) + '" width="' + (T.w - 4) + '" height="' + (T.dasar - T.atas - 10) + '" fill="' + KERTAS + '"/>';
  let papan = ''; for (let i = 1; i < 6; i++) papan += pahat(L + i * T.w / 6, T.atas + 12, T.dasar - T.atas - 24, Math.PI / 2, 1.3);
  g += satu(papan, '#b7d391') + '<g clip-path="url(#isi-tangki)">' + bidang([[L + 2, T.atas], [R - 2, T.atas], [R - 2, T.dasar], [L + 2, T.dasar]], '#2c6b4e', 0) + satu(papan, TENGAH) + '</g>';
  g += '<clipPath id="isi-tangki"><rect id="d-isi" x="' + L + '" width="' + T.w + '" y="' + T.dasar + '" height="0"/></clipPath>';
  const tx = '<text x="' + (L + T.w / 2) + '" y="' + (T.dasar - 26) + '" text-anchor="middle" class="d-saldo" style="font:900 58px var(--kepala)"';
  g += tx + ' fill="' + TUA + '"></text><g clip-path="url(#isi-tangki)">' + tx + ' fill="' + KERTAS + '"></text></g>';
  g += '<path d="M' + (L - 26) + ' ' + T.garis + 'H' + (R + 26) + '" stroke="' + TUA + '" stroke-width="6" stroke-dasharray="15 9"/>';
  const lb = isi => '<g text-anchor="middle" fill="' + isi + '"><text x="' + (L + T.w / 2) + '" y="' + (T.garis + 44) + '" class="d-biaya" style="font:900 36px var(--kepala)"></text><text x="' + (L + T.w / 2) + '" y="' + (T.garis + 69) + '" style="font:700 21px var(--badan)">biaya tutup</text></g>';
  g += lb(TUA) + '<g clip-path="url(#isi-tangki)">' + lb(KERTAS) + '</g>';
  g += '<path id="d-luap" d="M' + (L + 4) + ' ' + (T.garis - 26) + 'H' + (L - 16) + 'V' + (TANAH - 6) + 'H440" fill="none" stroke="' + TUA + '" stroke-width="9" opacity="0"/>';
  $('desa').innerHTML = g + bidang([[-400, 592], [1500, 592], [1500, 640], [-400, 640]], TUA, 1.6);
}

/* menara tripod besar di atas lubang sumur */
{
  let gores = ''; for (let i = 0; i < 13; i++) { const f = .1 + i * .065; gores += pahat(100 - 88 * f, 24 + 392 * f, 20, 1.79, 1.6) + pahat(100 + 86 * f, 24 + 392 * f, 20, 1.35, 1.6); }
  $('menara').innerHTML = '<g id="m-tripod">' + balok(100, 26, 146, 414, 11, '#2c6b4e') + balok(104, 14, 8, 420, 14, TUA) + balok(96, 14, 192, 420, 14, TUA) + satu(gores, PUCUK) +
    balok(56, 206, 144, 206, 9, TUA) + balok(30, 312, 170, 312, 9, TUA) +
    '<line id="m-tali" x1="100" y1="46" x2="100" y2="300" stroke="' + TUA + '" stroke-width="2.5"/><path d="M100 46Q150 210 160 392" fill="none" stroke="' + TUA + '" stroke-width="2.5"/>' +
    '<circle cx="100" cy="46" r="15" fill="' + TUA + '"/><circle cx="100" cy="46" r="6" fill="' + PUCUK + '"/>' +
    '<g id="m-timba">' + bidang([[91, 0], [109, 0], [109, 92], [91, 92]], TUA, .8) + '<rect x="95" y="8" width="10" height="78" fill="' + KERTAS + '"/><rect id="m-isi" x="95" y="26" width="10" height="60" fill="' + TUA + '"/></g>' +
    bidang([[136, 386], [184, 386], [184, 420], [136, 420]], TUA, 1) + '<circle cx="160" cy="390" r="15" fill="' + KERTAS + '" stroke="' + TUA + '" stroke-width="5"/><path d="M160 377v26M147 390h26" stroke="' + TUA + '" stroke-width="3" id="m-jari"/></g>' +
    '<g id="m-pelat" style="display:none">' + balok(100, 420, 100, 300, 15, TUA) + bidang([[18, 196], [182, 196], [182, 308], [18, 308]], TUA, 1.8) + '<text x="100" y="257" text-anchor="middle" style="font:900 56px var(--kepala)" fill="' + PUCUK + '">LUNAS</text><text x="100" y="288" text-anchor="middle" style="font:700 20px var(--badan)" fill="' + KERTAS + '" id="m-thn"></text></g>' +
    '<g class="gelembung" id="m-gas" style="display:none">' + [0, .55, 1.1, 1.65, 2.2, 2.75].map((d, i) => '<path d="M' + (86 + (i * 11) % 30) + ' 392q-12-14 0-28t0-28" fill="none" stroke="' + TUA + '" stroke-width="' + (4 + i % 3) + '" stroke-linecap="round" style="animation-delay:-' + d + 's"/>').join('') + '</g>' +
    bidang([[74, 398], [126, 398], [126, 424], [74, 424]], TUA, 1);
}

const thnHabis = () => 2026 + Math.max(1, R1.tec);
function gambarSumur() {
  const t = W1.t, habis = !R1.legacy && t >= R1.tec - 1e-6, S = R1.legacy || !W1.cicil ? 0 : saldoPada(t), C = W1.cost * 1e6, fase = diam ? 0 : t * 5.2;
  const y = 170 + 150 * Math.cos(fase), dalam = clamp((y - 250) / 40, 0, 1);
  $('m-timba').setAttribute('transform', 'translate(0 ' + (y + 40).toFixed(1) + ')');
  $('m-tali').setAttribute('y2', y + 42);
  $('m-isi').setAttribute('opacity', Math.sin(fase) > 0 && !habis ? 1 - dalam : 0);
  $('m-jari').setAttribute('transform', 'rotate(' + (fase * 120 % 360) + ' 160 390)');
  const penuh = TK.dasar - TK.garis, h = Math.min(penuh * S / C, TK.dasar - TK.atas - 8);
  $('d-isi').setAttribute('y', TK.dasar - h); $('d-isi').setAttribute('height', h);
  document.querySelectorAll('.d-biaya').forEach(e => { e.textContent = 'Rp' + nf(W1.cost, 1) + ' jt'; });
  document.querySelectorAll('.d-saldo').forEach(e => { e.textContent = 'Rp' + nf(S / 1e6) + ' jt'; });
  const lebih = Math.max(0, Math.floor(S / C + 1e-9) - 1);
  $('d-luap').setAttribute('opacity', S > C ? 1 : 0);
  TET.forEach((_, i) => { const on = i < lebih; $('tb' + i).style.display = on ? 'none' : ''; $('tl' + i).style.display = on ? '' : 'none'; });
  $('m-tripod').style.display = W1.tutup ? 'none' : ''; $('m-pelat').style.display = W1.tutup ? '' : 'none';
  $('m-thn').textContent = 'ditutup ' + thnHabis();
  $('m-gas').style.display = habis && !W1.cicil && !W1.tutup ? '' : 'none';
  const thn = 2027 + Math.min(Math.floor(t), Math.max(0, R1.tec - 1));
  $('thnv').textContent = thn;
  const tb = $('timba'), label = habis ? 'Turun ke dalam sumur' : 'Tahan untuk menimba';
  if (tb.textContent !== label) tb.textContent = label;
  let k;
  if (W1.tutup) k = lebih > 0 ? 'Sumurmu tertutup rapat, dan kelebihan tabungannya cukup untuk ' + lebih + ' sumur tetangga.' : S >= C ? 'Sumurmu tertutup rapat, dibayar tabungannya sendiri.' : 'Sumurmu tertutup rapat. Kekurangannya dibayar bersama oleh sumur yang lebih deras.';
  else if (habis && !W1.cicil) k = 'Minyaknya habis. Tagihan ' + juta(C) + ' datang, tangkinya kosong, dan gasnya terus keluar.';
  else if (habis) k = S >= C ? 'Minyaknya habis, tabungannya ' + nf(S / C, 1) + ' kali biaya menutup sumur ini. Sisanya menutup sumur tetangga.' : 'Minyaknya habis, tabungannya baru ' + juta(S) + '. Kurang ' + juta(C - S) + ', diambil dari dana bersama.';
  else if (!W1.cicil) k = 'Semua uang dibagi habis. Tangkinya tetap kosong.';
  else k = S >= C ? (lebih > 0 ? 'Kelebihannya sudah cukup untuk menutup ' + lebih + ' sumur tetangga.' : 'Biaya tutup sumur ini sudah lunas. Setelah ini, kelebihannya untuk sumur tetangga.') : 'Masih ' + nf(lajuPada(t), 2) + ' barel per hari. Terkumpul ' + juta(S) + ' dari ' + juta(C) + '.';
  if ($('kabar').textContent !== k) $('kabar').textContent = k;
}

/* gulir memajukan tahun: 12% pertama untuk judul, sisanya untuk menimba */
const JUDUL = .12, HABIS = .93;
let P1 = -1;
const majuKe = p => clamp((p - JUDUL) / (HABIS - JUDUL), 0, 1);
function adeganSumur(p) {
  P1 = p;
  const b = clamp(p / JUDUL, 0, 1), buka = $('buka'), th = $('tahun');
  buka.style.transform = 'translateY(' + (-b * 70) + 'px)'; buka.style.opacity = clamp(1 - b * 1.5, 0, 1); buka.style.visibility = b >= .8 ? 'hidden' : '';
  th.style.visibility = b >= .7 ? 'visible' : 'hidden'; th.style.opacity = clamp((b - .7) / .3, 0, 1);
  const s = majuKe(p);
  W1.t = s * R1.tec;
  if (W1.t < R1.tec - 1e-6 && W1.tutup) { W1.tutup = false; tinggiSemen(0); }
  $('matahari').setAttribute('transform', 'translate(' + (s * 60 + (innerWidth < 900 ? 175 : 0)) + ' ' + (s * s * 420) + ')');
  $('bukit1').setAttribute('transform', 'translate(' + (-s * 26) + ' ' + s * 10 + ')'); $('bukit2').setAttribute('transform', 'translate(' + (-s * 52) + ' ' + s * 6 + ')');
  gambarSumur();
}
const elP = $('permukaan'), tinggiGulir = () => elP.offsetHeight - $('layar1').offsetHeight;
const keP = p => elP.offsetTop - 46 + tinggiGulir() * p;
let tahan = false, akhir = 0, mulaiTahan = 0;
function lompat(y) { document.documentElement.style.scrollBehavior = 'auto'; scrollTo(0, y); document.documentElement.style.scrollBehavior = ''; }
function putar(ts) {
  if (!tahan) return;
  const dt = Math.min(.05, (ts - (akhir || ts)) / 1000); akhir = ts;
  const p = Math.max(P1, JUDUL * .9) + dt / 8;
  lompat(keP(Math.min(p, HABIS + .02)));
  if (p >= HABIS + .01) { lepas(); return; }
  requestAnimationFrame(putar);
}
function lepas() { tahan = false; }
const tombolTimba = $('timba'), habisKah = () => W1.t >= R1.tec - 1e-6;
const setahun = () => lompat(keP(Math.min(HABIS + .01, JUDUL + (HABIS - JUDUL) * Math.min(1, (Math.floor(W1.t + 1e-6) + 1.02) / R1.tec))));
function mulai() { if (habisKah() || tahan) return; tahan = true; akhir = 0; mulaiTahan = performance.now(); requestAnimationFrame(putar); }
let telanKlik = false;
tombolTimba.addEventListener('pointerdown', e => { if (e.button) return; telanKlik = !habisKah(); if (telanKlik) { try { tombolTimba.setPointerCapture(e.pointerId); } catch (x) {} mulai(); } });
['pointerup', 'pointercancel', 'lostpointercapture'].forEach(n => tombolTimba.addEventListener(n, () => { if (tahan && performance.now() - mulaiTahan < 180) setahun(); lepas(); }));
tombolTimba.addEventListener('contextmenu', e => e.preventDefault());
tombolTimba.addEventListener('keydown', e => { if ((e.key === ' ' || e.key === 'Enter') && !habisKah()) { e.preventDefault(); telanKlik = true; mulai(); } });
tombolTimba.addEventListener('keyup', e => { if (tahan) { e.preventDefault(); if (performance.now() - mulaiTahan < 180) setahun(); lepas(); } });
tombolTimba.addEventListener('blur', lepas);
tombolTimba.addEventListener('click', () => { if (telanKlik) { telanKlik = false; return; } if (habisKah()) $('semua').scrollIntoView(); else setahun(); });
function tandaiMode() {
  $('mode').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String((b.dataset.m === 'cicil') === W1.cicil)));
  $('ukuran').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.q === W1.q0)));
}
$('mode').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; W1.cicil = b.dataset.m === 'cicil'; W1.tutup = false; tinggiSemen(0); tandaiMode(); adeganSumur(P1); });
$('ukuran').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; W1.q0 = +b.dataset.q; $('q0').value = W1.q0; W1.tutup = false; tinggiSemen(0); paspor(); adeganSumur(P1); });

/* ------------------------------------------------------------ 45.095 sumur sebagai titik */
const kanvas = $('titik'), NT = 4510;
let qRata = .275, titik = [], tinggiKolom = 0;
/* pengambilan contoh sama dengan SL.kabupaten: sumur mana yang hampir kering, dan tahun tutup sisanya */
function bagiTitik() {
  const sg = 1.1, mu = Math.log(qRata) - sg * sg / 2, frac = x => x - Math.floor(x), r = benih(9), out = [];
  for (let i = 0; i < NT; i++) {
    const q0 = Math.exp(mu + sg * SL.invNorm((i + .5) / NT)), D = .05 + .25 * frac((i + 1) * .6180339887498949);
    let th = -1;
    if (q0 > .1) { th = Math.min(30, Math.max(1, Math.ceil(Math.log(q0 / .1) / -Math.log(1 - D)))); if (frac((i + 1) * .5698402909980532) < .25) th = Math.min(th, 3); }
    out.push({ th, r: r(), u: r() });
  }
  /* tempat awal diacak supaya yang hampir kering tersebar */
  const urut = out.map((_, i) => i).sort((a, b) => out[a].u - out[b].u); urut.forEach((i, k) => { out[i].k = k; });
  titik = out; susunTitik();
  $('t-warisan').textContent = nf(100 * out.filter(o => o.th < 0).length / NT) + '%';
}
function susunTitik() {
  const W = kanvas.clientWidth, H = kanvas.clientHeight; if (!W || !H) return;
  const dpr = Math.min(2, devicePixelRatio || 1); kanvas.width = W * dpr; kanvas.height = H * dpr;
  const t = 20, b = 44, h = H - t - b, s = Math.sqrt(W * h / NT) * .985, kol = Math.floor(W / s);
  /* baris menurut tahun */
  const hit = {}; titik.forEach(o => { hit[o.th] = (hit[o.th] || 0) + 1; });
  const lebarW = W * .2, sela = W * .035, lebarT = (W - lebarW - sela) / 30, puncak = Math.max(...Object.keys(hit).filter(k => k > 0).map(k => hit[k]));
  const ac = s < 5 ? .2 : .34;
  let d = 1; for (let c = 9; c > .8; c -= .05) { const m = Math.max(1, Math.floor((lebarT - 1) / c)); if (Math.ceil(puncak / m) * c <= h - 26) { d = c; break; } }
  const m = Math.max(1, Math.floor((lebarT - 1) / d)), mw = Math.floor(lebarW / d), n = {};
  const kiriB = W - 8, dB = Math.min(s, 6), mB = Math.floor(kiriB / dB); let jatuh = 0;
  titik.forEach(o => {
    o.x0 = (o.k % kol + .5) * s + (o.r - .5) * s * ac; o.y0 = t + (Math.floor(o.k / kol) + .5 + (o.u * 97 % 1 - .5) * ac) * s;
    if (o.th < 0) { o.x1 = (jatuh % mB + .5) * dB; o.y1 = H - b - (Math.floor(jatuh / mB) + .5) * dB; jatuh++; } else { o.x1 = o.x0; o.y1 = o.y0; }
    const i = n[o.th] = (n[o.th] || 0) + 1, kk = o.th < 0 ? mw : m, x = o.th < 0 ? 0 : lebarW + sela + (o.th - 1) * lebarT;
    o.x2 = x + ((i - 1) % kk + .5) * d; o.y2 = H - b - (Math.floor((i - 1) / kk) + .5) * d;
  });
  titik.info = { W, H, dpr, b, s, d, lebarW, sela, lebarT, hit, m }; gambarTitik();
}
let F2 = 0, F3 = 0;
const lembut = x => x * x * (3 - 2 * x);
function gambarTitik() {
  const q = titik.info; if (!q) return;
  const c = kanvas.getContext('2d'); c.setTransform(q.dpr, 0, 0, q.dpr, 0, 0); c.clearRect(0, 0, q.W, q.H);
  const jari = q.s * .33 + (q.d * .4 - q.s * .33) * F3;
  [[false, TUA], [true, '#4f8a5a']].forEach(([w, isi]) => {
    c.beginPath();
    titik.forEach(o => {
      if ((o.th < 0) !== w) return;
      const a = lembut(clamp(F2 * 1.7 - o.r * .7, 0, 1)), e = lembut(clamp(F3 * 1.7 - o.r * .7, 0, 1));
      const x = o.x0 + (o.x1 - o.x0) * a, y = o.y0 + (o.y1 - o.y0) * a * a, X = x + (o.x2 - x) * e, Y = y + (o.y2 - y) * e;
      c.moveTo(X + jari, Y); c.arc(X, Y, jari, 0, 6.2832);
    });
    c.fillStyle = w && F2 > .05 ? isi : TUA; c.fill();
  });
  if (F3 > .6) {
    c.globalAlpha = clamp((F3 - .6) / .4, 0, 1); c.fillStyle = TUA; const y = q.H - q.b, sm = q.W < 460;
    c.fillRect(0, y + 2, q.W, 3); c.font = '700 ' + (sm ? 12 : 15) + 'px "Sofia Sans",sans-serif'; c.textAlign = 'left'; c.fillText(sm ? 'kering' : 'hampir kering', 0, y + 22);
    c.textAlign = 'center';
    [3, 9, 19, 29].forEach(t => c.fillText(2026 + t, Math.min(q.W - 18, q.lebarW + q.sela + (t - .5) * q.lebarT), y + 22));
    const x = q.lebarW + q.sela + 2.5 * q.lebarT, n = q.hit[3], at = y - Math.ceil(n / q.m) * q.d;
    c.textAlign = 'left'; c.font = '900 ' + (sm ? 21 : 32) + 'px "Londrina Solid",sans-serif'; c.fillText('gelombang 2029', x + q.lebarT, Math.max(at + 26, 30));
    c.globalAlpha = 1;
  }
}
$('skenario').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; qRata = +b.dataset.q; $('skenario').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); bagiTitik(); });
const TAHAP2 = [...$('langkah-semua').children], TAHAP6 = [...$('langkah-tutup').children];
/* 0 saat langkah baru muncul di bawah layar, 1 saat sudah enak dibaca */
const masuk = (el, a = .95, b = .42) => { const r = el.getBoundingClientRect(), sempit = innerWidth <= 900; return clamp((innerHeight * (sempit ? 1 : a) - r.top - (sempit ? 0 : r.height * .3)) / (innerHeight * (a - b)), 0, 1); };
function adeganTitik() { const f = masuk(TAHAP2[1]), g = masuk(TAHAP2[2]); if (f !== F2 || g !== F3) { F2 = f; F3 = g; gambarTitik(); } }

/* ------------------------------------------------------------ paspor */
function qrSvg(text) {
  const q = new QRLIB.QRCode(-1, QRLIB.ECL.M); q.addData(text); q.make();
  const n = q.getModuleCount(); let d = '';
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += 'M' + c + ' ' + r + 'h1v1h-1z';
  return '<svg viewBox="-2 -2 ' + (n + 4) + ' ' + (n + 4) + '" shape-rendering="crispEdges" aria-hidden="true"><path d="' + d + '" fill="#000"/></svg>';
}
/* motif garis halus seperti kertas paspor */
document.querySelectorAll('.hal').forEach((h, k) => {
  let d = '';
  for (let j = 0; j < 26; j++) {
    for (let i = 0; i <= 60; i++) {
      const x = i * 10, y = 16 * j + 12 * Math.sin(i / 5 + j * .42 + k * 1.3) + 9 * Math.sin(i / 2.3 - j * .3);
      d += (i ? 'L' : 'M') + x + ' ' + y.toFixed(1);
    }
  }
  h.insertAdjacentHTML('afterbegin', '<svg class="motif" viewBox="0 0 600 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path d="' + d + '" fill="none" stroke="#c9dda3" stroke-width="1.2"/></svg>');
});
const TAUTAN = 'https://revanzaraffy17-lab.github.io/sumur-lunas/', KUNCI = ['q0', 'cost', 'serah', 'D', 'icp', 'tarif', 'id', 'kurs', 'r', 'qec', 'yr'];
function tautan(dasar) {
  const q = KUNCI.filter(k => $(k).value !== $(k).defaultValue).map(k => k + '=' + encodeURIComponent($(k).value)).join('&');
  return dasar + (q ? '?' + q : '') + '#paspor';
}
function paspor() {
  for (const k of ['q0', 'D', 'cost', 'icp', 'tarif', 'serah']) W1[k] = +$(k).value;
  W1.kurs = angka('kurs', 18400); W1.r = angka('r', 4); W1.qec = angka('qec', .1); W1.id = $('id').value || '-';
  R1 = hitung();
  W1.t = majuKe(P1) * R1.tec;
  $('q0v').textContent = nf(W1.q0, 2) + ' barel per hari'; $('Dv').textContent = nf(W1.D) + '%'; $('costv').textContent = 'Rp' + nf(W1.cost, 1) + ' juta';
  $('icpv').textContent = 'USD' + nf(W1.icp); $('tarifv').textContent = nf(W1.tarif) + '%'; $('serahv').textContent = nf(W1.serah) + '%';
  const C = W1.cost * 1e6, yr = $('yr'); yr.max = Math.max(1, R1.tec); yr.disabled = R1.legacy;
  const n = clamp(+yr.value, 1, Math.max(1, R1.tec)), row = R1.rows[n - 1], thn = 2026 + n;
  $('yrv').textContent = R1.legacy ? '2027' : thn;
  $('p-id').textContent = W1.id; $('p-year').textContent = R1.legacy ? '2027' : thn + ' (tahun ke-' + n + ')';
  $('p-pen').textContent = 'maks. Rp' + nf(R1.penambangBbl) + ' per barel';
  $('p-levy').textContent = R1.legacy ? 'tidak ada' : nf(W1.tarif) + '%, Rp' + nf(R1.levyBbl) + ' per barel';
  const rl = R1.legacy ? 0 : row.rl, S = R1.legacy ? 0 : row.S, st = R1.legacy ? 'Jendela warisan' : n >= R1.tec ? 'Habis, siap ditutup' : 'Mencicil';
  $('p-status').textContent = st;
  $('p-q').textContent = R1.legacy ? nf(W1.q0, 2) + ' barel per hari' : nf(row.rate, 2) + ' barel per hari';
  $('p-saldo').textContent = R1.legacy ? 'dibiayai dana publik' : juta(S) + ' dari ' + juta(C);
  const cap = $('cap'), ada = !R1.legacy && (rl >= 1 || n >= R1.tec);
  cap.className = 'cap' + (ada ? ' ada' : '') + (rl < 1 ? ' kurang' : '');
  cap.innerHTML = rl >= 1 ? 'LUNAS<small>' + nf(rl * 100) + '% biaya tutup</small>' : 'KURANG<small>baru ' + nf(rl * 100) + '%</small>';
  $('qr').innerHTML = qrSvg(tautan(TAUTAN)); $('qr').setAttribute('aria-label', 'Kode QR yang membuka paspor ' + W1.id + ' ini');
  const isi = s => (s.toUpperCase().replace(/[^A-Z0-9]/g, '<') + '<'.repeat(44)).slice(0, 44);
  $('mrz').textContent = isi('SW<IDN<' + W1.id + '<<' + st.replace(/,/g, '')) + '\n' + isi(thn + '<Q' + Math.round((R1.legacy ? W1.q0 : row.rate) * 100) + '<S' + Math.round(S / 1e5) + '<RL' + Math.round(rl * 100) + '<<CONTOH');
  let c;
  if (R1.legacy) c = 'Produksi sumur ini sudah di bawah batas habis. Ia masuk <b>jendela warisan</b>: ditutup dengan dana publik sekali jalan sebesar ' + juta(C) + '.';
  else {
    const m = R1.marginPct;
    c = 'Sumur ini berproduksi <b>' + R1.tec + ' tahun</b> dan mengumpulkan <b>' + nf(R1.coverage * 100) + '%</b> biaya tutupnya. ' + (R1.coverage >= 1 ? 'Sisanya ' + juta(R1.saldo - C) + ' membantu menutup sumur lain. ' : 'Kekurangannya ' + juta(C - R1.saldo) + ' ditanggung dana bersama. ');
    c += m < 0 ? 'Pengelola malah rugi, karena minyak yang tidak diserahkan tetap kena pungutan.' : 'Pengelola masih memegang ' + nf(m * 100, 1) + '% harga minyak dari tiap barel.';
    if (W1.serah < 90) c += ' Setoran di bawah 90% memicu <b>uji mendadak</b> oleh kru dari desa lain.';
  }
  $('cerita1').innerHTML = c;
  gambarSaldo(n);
  tandaiMode();
  gambarSumur();
}
function gambarSaldo(n) {
  const svg = $('c1'), [W, H] = ukur(svg), rows = R1.rows, C = W1.cost, p = { l: 44, r: 10, t: 26, b: 26 };
  if (!rows.length) { svg.innerHTML = teks(0, 40, 'Tidak ada pungutan dari sumur ini.', 'class="t"'); return; }
  const sc = skala(0, Math.max(C * 1.15, rows[rows.length - 1].S / 1e6), 4), N = rows.length, bw = (W - p.l - p.r) / N;
  const Y = v => H - p.b - (H - p.t - p.b) * v / sc.hi;
  let g = '';
  for (let v = 0; v <= sc.hi + 1e-6; v += sc.step) g += garis(p.l, Y(v), W - p.r, Y(v)) + teks(p.l - 8, Y(v) + 5, nf(v), 'text-anchor="end"');
  g += teks(0, 12, 'Rp juta');
  rows.forEach((r, i) => {
    const v = r.S / 1e6, x = p.l + bw * i + 1.5, w = Math.max(2, bw - 3), y = Y(v), on = i < n;
    g += '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + Math.max(0, Y(0) - y) + '" fill="' + (on ? '#4f8a5a' : 'none') + '" stroke="#4f8a5a" stroke-width="1.5"' + (on ? '' : ' stroke-dasharray="3 3"') + '/>';
    if (i % Math.ceil(N / 6) === 0) g += teks(p.l + bw * (i + .5), H - 6, 2027 + i, 'text-anchor="middle"');
  });
  g += garis(p.l, Y(C), W - p.r, Y(C), 'stroke="' + TUA + '" stroke-width="3.5" stroke-dasharray="9 5"') + teks(W - p.r, Y(C) - 8, 'biaya tutup', 'text-anchor="end" class="t" paint-order="stroke" stroke="' + KERTAS + '" stroke-width="5"');
  svg.innerHTML = g;
  svg.onpointermove = e => { const b = svg.getBoundingClientRect(), i = Math.floor((e.clientX - b.left - p.l) / bw); if (i < 0 || i >= N) return tutupTip(); tampilTip('<b>' + (2027 + i) + '</b>Saldo ' + juta(rows[i].S) + '<br>' + nf(rows[i].rl * 100) + '% biaya tutup', e.clientX, e.clientY); };
  svg.onpointerleave = tutupTip;
}
$('f1').addEventListener('input', () => { W1.tutup = false; tinggiSemen(0); $('pesan1').textContent = ''; paspor(); });
$('reset1').addEventListener('click', () => { $('f1').reset(); W1.tutup = false; W1.cicil = true; tinggiSemen(0); $('pesan1').textContent = ''; paspor(); });
$('salin').addEventListener('click', async () => {
  const u = tautan(location.protocol === 'file:' ? TAUTAN : location.origin + location.pathname);
  try { await navigator.clipboard.writeText(u); $('pesan1').textContent = 'Tautan tersalin. Kode QR di paspor membuka halaman yang sama.'; }
  catch (x) { $('pesan1').textContent = 'Salin sendiri tautan ini: ' + u; }
});
$('cetak').addEventListener('click', () => print());
document.querySelectorAll('form').forEach(f => f.addEventListener('submit', e => e.preventDefault()));

/* ------------------------------------------------------------ tarif: seret batang */
const TH = 30, tarif = Array(TH).fill(5);
let bandingTL = false, namaKebijakan = 'T5', fokusTh = 0;
const parKab = x => Object.assign({ N: angka('N', 45095), meanQ: angka('mq', .275), sigma: angka('sg', 1.1), dmin: .05, dmax: .3, cost: angka('cost2', 59.6), icp: angka('icp2', 90), kurs: 18400, r: angka('r2', 4) / 100, fFail: angka('ff', 25) / 100, u: angka('u', 0) / 100, closeYear: 3, policy: 'T5' }, x);
const miliar = x => x >= 1e12 ? 'Rp' + nf(x / 1e12, 2) + ' triliun' : 'Rp' + nf(x / 1e9) + ' miliar';
const minusTh = k => k.rows.find(r => r.bal < 0).year;
let XB = null;
function kabupaten() {
  const kita = SL.kabupaten(parKab({ manual: tarif.map(x => x / 100) })), TL = SL.kabupaten(parKab({ policy: 'TL' }));
  if (namaKebijakan === 'TL') bandingTL = true;
  const v = $('vonis'); v.classList.toggle('minus', !kita.noDeficit);
  v.textContent = kita.noDeficit ? 'Dana aman 30 tahun dengan tarif rerata ' + nf(kita.tarifEfektif * 100, 1) + '%.' : 'Dana minus ' + miliar(kita.talangan) + ', mulai ' + minusTh(kita) + '.';
  const ringkas = k => 'rerata ' + nf(k.tarifEfektif * 100, 1) + '%, ' + (k.noDeficit ? 'tanpa minus' : 'minus ' + miliar(k.talangan));
  $('cerita2').innerHTML = namaKebijakan === 'TL' ? 'Tangga Lunas melihat tagihan 2029 dari jauh, jadi tarif bergerak sedikit demi sedikit. Rasio lunas akhir 2029: <b>' + nf(TL.rl2029 * 100) + '%</b>' + '. Angka ini naik kalau biaya penutupan ditekan atau produksi sumurnya lebih tinggi.'
    : bandingTL ? 'Pilihanmu ' + ringkas(kita) + '. Tangga Lunas (garis putus) <b>' + ringkas(TL) + '</b>.' : 'Tarif hanya boleh bergerak dari 5 sampai 8%. Kalau terlalu tinggi, pengelola kehabisan margin.';
  /* tarif */
  let svg = $('c2'), [W, H] = ukur(svg);
  const p = { l: 52, r: 8, t: 14, b: 26 }, bw = (W - p.l - p.r) / TH, Y = x => H - p.b - (H - p.t - p.b) * x / 8;
  XB = { p, bw, H };
  let g = '';
  [0, 5, 6, 7, 8].forEach(x => { g += garis(p.l, Y(x), W - p.r, Y(x)) + teks(p.l - 8, Y(x) + 5, x + '%', 'text-anchor="end"'); });
  const tahun = i => { const st = W < 520 ? 10 : 5; return i === 2 ? '2029' : i > 4 && (2027 + i) % st === 0 ? 2027 + i : ''; };
  tarif.forEach((x, i) => {
    g += '<rect class="kena" data-i="' + i + '" tabindex="' + (i === fokusTh ? 0 : -1) + '" role="slider" aria-valuemin="5" aria-valuemax="8" aria-valuenow="' + x + '" aria-label="Tarif ' + (2027 + i) + '" x="' + (p.l + bw * i + 1.5) + '" y="' + Y(x) + '" width="' + (bw - 3) + '" height="' + (Y(0) - Y(x)) + '" fill="' + JAMBU + '" stroke="' + TUA + '" stroke-width="2"/>';
    g += '<rect x="' + (p.l + bw * i + bw * .28) + '" y="' + (Y(x) + 6) + '" width="' + bw * .44 + '" height="3" fill="' + TUA + '" pointer-events="none"/>';
    if (tahun(i)) g += teks(p.l + bw * (i + .5), H - 6, tahun(i), 'text-anchor="middle"' + (i === 2 ? ' class="t"' : ''));
  });
  const tangga = rows => rows.map((r, i) => (i ? 'L' : 'M') + (p.l + bw * i) + ' ' + Y(r.rate * 100) + 'H' + (p.l + bw * (i + 1))).join('');
  if (bandingTL && namaKebijakan !== 'TL') g += '<path d="' + tangga(TL.rows) + '" fill="none" stroke="' + TUA + '" stroke-width="4" stroke-dasharray="7 5" pointer-events="none"/>';
  const aktif = document.activeElement && document.activeElement.closest && document.activeElement.closest('#c2');
  svg.innerHTML = g;
  if (aktif) svg.querySelector('[data-i="' + fokusTh + '"]').focus({ preventScroll: true });
  /* saldo */
  svg = $('c3'); [W, H] = ukur(svg);
  const b = kita.rows.map(r => r.bal / 1e9), sc = skala(Math.min(0, ...b), Math.max(100, ...b), 4), Z = x => H - p.b - (H - p.t - p.b) * (x - sc.lo) / (sc.hi - sc.lo);
  g = '<defs><pattern id="arsir" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="3.4" height="7" fill="' + TUA + '"/></pattern></defs>';
  for (let x = sc.lo; x <= sc.hi + 1e-6; x += sc.step) g += garis(p.l, Z(x), W - p.r, Z(x), Math.abs(x) < 1e-6 ? 'stroke="currentColor" stroke-width="2"' : 0) + teks(p.l - 8, Z(x) + 5, x < -1e-6 ? '-' + nf(-x) : nf(Math.abs(x)), 'text-anchor="end"');
  b.forEach((x, i) => {
    const y0 = Z(0), y = Z(x);
    g += '<rect x="' + (p.l + bw * i + 1.5) + '" width="' + (bw - 3) + '" y="' + Math.min(y, y0) + '" height="' + Math.max(1, Math.abs(y0 - y)) + '" fill="' + (x < 0 ? 'url(#arsir)' : TUA) + '" stroke="' + TUA + '" stroke-width="' + (x < 0 ? 1.5 : 0) + '"/>';
    if (tahun(i)) g += teks(p.l + bw * (i + .5), H - 6, tahun(i), 'text-anchor="middle"' + (i === 2 ? ' class="t"' : ''));
  });
  svg.innerHTML = g;
  svg.onpointermove = e => { const r = svg.getBoundingClientRect(), i = Math.floor((e.clientX - r.left - p.l) / bw); if (i < 0 || i >= TH) return tutupTip(); const q = kita.rows[i]; tampilTip('<b>' + q.year + '</b>Pungutan ' + miliar(q.levy) + '<br>Biaya penutupan ' + miliar(q.close) + '<br>Saldo ' + (q.bal < 0 ? 'minus ' : '') + miliar(Math.abs(q.bal)), e.clientX, e.clientY); };
  svg.onpointerleave = tutupTip;
  $('kebijakan').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.p === namaKebijakan)));
}
let jadwal = 0;
const nanti = () => { if (!jadwal) jadwal = requestAnimationFrame(() => { jadwal = 0; kabupaten(); }); };
let seret = false;
function tarikBatang(e) {
  const r = $('c2').getBoundingClientRect(), i = Math.floor((e.clientX - r.left - XB.p.l) / XB.bw);
  if (i < 0 || i >= TH) return;
  const x = clamp(Math.round(8 * (XB.H - XB.p.b - (e.clientY - r.top)) / (XB.H - XB.p.t - XB.p.b)), 5, 8);
  fokusTh = i;
  if (tarif[i] !== x) { tarif[i] = x; namaKebijakan = ''; nanti(); }
}
$('c2').addEventListener('pointerdown', e => { seret = true; try { $('c2').setPointerCapture(e.pointerId); } catch (x) {} tarikBatang(e); e.preventDefault(); });
$('c2').addEventListener('pointermove', e => { if (seret) tarikBatang(e); });
['pointerup', 'pointercancel'].forEach(n => $('c2').addEventListener(n, () => { seret = false; }));
$('c2').addEventListener('keydown', e => {
  const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (!d) return;
  e.preventDefault(); fokusTh = clamp(fokusTh + d[0], 0, TH - 1);
  if (d[1]) { tarif[fokusTh] = clamp(tarif[fokusTh] + d[1], 5, 8); namaKebijakan = ''; }
  kabupaten();
});
function pakai(pol) { namaKebijakan = pol; const k = SL.kabupaten(parKab({ policy: pol })); k.rows.forEach((r, i) => { tarif[i] = Math.round(r.rate * 100); }); kabupaten(); }
$('kebijakan').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { if (b.dataset.p !== 'TL') bandingTL = bandingTL || b.dataset.p === 'TL6'; pakai(b.dataset.p); } });
function ubahKab() { $('biaya2').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.c === $('cost2').value))); if (namaKebijakan) pakai(namaKebijakan); else kabupaten(); }
$('biaya2').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { $('cost2').value = b.dataset.c; ubahKab(); } });
$('f2').addEventListener('input', ubahKab);

/* ------------------------------------------------------------ antrean: pilih di peta */
const SUMUR = SL.contoh(), pilihan = new Set();
let DAFTAR = SUMUR;
let bandingA = false;
/* kondisi dibaca dari bentuk: utuh, retak, berlubang, menyembur */
function lambang(kond, x, y, r) {
  const isi = 'fill="' + JAMBU + '"', grs = 'stroke="' + PEKAT + '" stroke-width="' + Math.max(2, r * .2) + '" fill="none"', cincin = '<circle cx="' + x + '" cy="' + y + '" r="' + r * .74 + '" fill="' + PEKAT + '" stroke="' + JAMBU + '" stroke-width="' + r * .42 + '"/>';
  if (kond === 'terbuka') return cincin;
  if (kond === 'bocor') { let d = ''; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4 + .2, c = Math.cos(a), n = Math.sin(a); d += 'M' + (x + c * r * 1.08) + ' ' + (y + n * r * 1.08) + 'L' + (x + c * r * 1.6) + ' ' + (y + n * r * 1.6); } return '<path d="' + d + '" stroke="' + JAMBU + '" stroke-width="' + Math.max(2.4, r * .26) + '"/>' + cincin; }
  const bulat = '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" ' + isi + '/>';
  return kond === 'retak' ? bulat + '<path d="M' + (x - r * .25) + ' ' + (y - r) + 'l' + r * .35 + ' ' + r * .7 + 'l' + -r * .4 + ' ' + r * .5 + 'l' + r * .45 + ' ' + r * .8 + '" ' + grs + '/>' : bulat;
}
$('legenda').innerHTML = [['baik', 'Baik'], ['retak', 'Retak'], ['terbuka', 'Terbuka'], ['bocor', 'Bocor']].map(k => '<li><svg viewBox="-14 -14 28 28" aria-hidden="true">' + lambang(k[0], 0, 0, 8.4) + '</svg>' + k[1] + '</li>').join('') + '<li><svg viewBox="-14 -14 28 28" aria-hidden="true"><rect x="-10" y="-10" width="20" height="20" fill="' + KERTAS + '"/><path d="M-5 0l4 4 7-8" stroke="' + TUA + '" stroke-width="3" fill="none"/></svg>Kamu tutup</li>';
const dana = () => +$('dana').value, jatah = () => +$('kru').value * 18;
const jumlah = (a, f) => a.reduce((s, x) => s + f(x), 0);
const poinS = s => { const k = SL.poin(s); return k.jarak + k.emisi + k.kondisi; };
function antrean(pesan) {
  const milik = DAFTAR.filter(s => pilihan.has(s.id)), pakaiD = jumlah(milik, s => s.biaya), sisa = dana() - pakaiD;
  const q = SL.antrean(DAFTAR, dana(), jatah()), pas = q.filter(r => r.tutup).map(r => r.s), idPas = new Set(pas.map(s => s.id));
  $('danav').textContent = 'Rp' + nf(dana()) + ' juta'; $('kruv').textContent = $('kru').value + ' kru, ' + jatah() + ' sumur';
  $('sisa').textContent = 'Rp' + nf(sisa) + ' juta'; $('takar').style.transform = 'scaleX(' + clamp(sisa / dana(), 0, 1) + ')';
  $('jatah').textContent = milik.length + ' dari ' + jatah() + ' sumur';
  $('pesan3').textContent = pesan || (milik.length ? '' : 'Ketuk tanda merah jambu untuk menutup sumurnya.');
  const svg = $('c4'), [W, H] = ukur(svg), p = { l: 46, r: 14, t: 22, b: 58 };
  const lx = Math.log(10), hx = Math.log(3600), ly = Math.log(.07), hy = Math.log(24);
  const X = v => p.l + (W - p.l - p.r) * (Math.log(v) - lx) / (hx - lx), Y = v => H - p.b - (H - p.t - p.b) * (Math.log(v) - ly) / (hy - ly);
  let g = '';
  g += '<rect x="' + p.l + '" y="' + p.t + '" width="' + (X(50) - p.l) + '" height="' + (H - p.t - p.b) + '" fill="#2c6b4e"/><rect x="' + X(50) + '" y="' + p.t + '" width="' + (X(150) - X(50)) + '" height="' + (H - p.t - p.b) + '" fill="#22604a"/>';
  [1, 3.4, 9].forEach(v => { g += garis(p.l, Y(v), W - p.r, Y(v), 'stroke="currentColor" stroke-opacity=".45" stroke-dasharray="2 5"') + teks(p.l - 8, Y(v) + 5, nf(v, v === 3.4 ? 1 : 0), 'text-anchor="end"'); });
  g += garis(p.l, H - p.b, W - p.r, H - p.b, 'stroke="currentColor" stroke-width="3"');
  [50, 150, 500, 1500].forEach(v => { g += garis(X(v), H - p.b, X(v), H - p.b + 7, 'stroke="currentColor" stroke-width="2"') + teks(X(v), H - p.b + 23, nf(v) + (v < 1500 && X(500) - X(150) < 60 ? '' : ' m'), 'text-anchor="middle"'); });
  g += teks(p.l, H - 10, 'Jarak ke rumah terdekat', 'class="t"') + teks(0, 12, 'Gas bocor, g metana per jam', 'class="t"');
  g += '<g transform="translate(' + (p.l + 4) + ' ' + (H - p.b) + ')" stroke="currentColor" stroke-width="2.5" stroke-linejoin="round"><path d="M4 0v-20h26V0" fill="' + TUA + '"/><path d="M-1-19l18-15 18 15z" fill="' + KERTAS + '"/></g>';
  const kecil = W < 520 ? .8 : 1;
  DAFTAR.slice().sort((a, b) => b.biaya - a.biaya).forEach(s => {
    const x = X(clamp(s.jarak, 10, 3600)), y = Y(clamp(s.emisi, .07, 24)), r = (4 + Math.sqrt(s.biaya) * 1.15) * kecil, on = pilihan.has(s.id);
    g += '<g class="s" data-id="' + s.id + '" tabindex="0" role="button" aria-pressed="' + on + '" aria-label="' + s.id + ', ' + nf(s.jarak) + ' meter dari rumah, gas ' + nf(s.emisi, 1) + ' gram per jam, ' + s.kondisi + ', biaya Rp' + nf(s.biaya) + ' juta">';
    g += '<circle cx="' + x + '" cy="' + y + '" r="' + Math.max(r, 14) + '" fill="transparent"/>';
    if (bandingA && idPas.has(s.id)) g += '<circle cx="' + x + '" cy="' + y + '" r="' + (s.kondisi === 'bocor' && !on ? r * 1.6 + 5 : on ? r * 1.42 + 5 : r + 6) + '" fill="none" stroke="' + KERTAS + '" stroke-width="3.5"/>';
    g += on ? '<rect x="' + (x - r) + '" y="' + (y - r) + '" width="' + 2 * r + '" height="' + 2 * r + '" fill="' + KERTAS + '"/><path d="M' + (x - r * .5) + ' ' + y + 'l' + r * .4 + ' ' + r * .42 + 'l' + r * .65 + ' ' + -r * .8 + '" stroke="' + TUA + '" stroke-width="3" fill="none"/>' : lambang(s.kondisi, x, y, r);
    g += '<circle class="sorot" cx="' + x + '" cy="' + y + '" r="' + (r + 7) + '" fill="none"/>';
    g += '</g>';
  });
  const a = document.activeElement, f = a && a.dataset && a.closest && a.closest('#c4') ? a.dataset.id : null;
  svg.innerHTML = g;
  if (f) { const n = svg.querySelector('[data-id="' + f + '"]'); if (n) n.focus({ preventScroll: true }); }
  const tot = jumlah(DAFTAR, s => s.emisi), dekat = DAFTAR.filter(s => s.jarak < 50).length;
  if (bandingA) {
    const baris = [['Sumur ditutup', x => x.length, x => nf(x)], ['Gas yang berhenti', x => 100 * jumlah(x, s => s.emisi) / tot, x => nf(x) + '%'], ['Sumur dekat rumah (di bawah 50 m)', x => x.filter(s => s.jarak < 50).length, x => x + ' dari ' + dekat], ['Poin bahaya yang hilang', x => jumlah(x, poinS), x => nf(x)], ['Dana terpakai', x => jumlah(x, s => s.biaya), x => 'Rp' + nf(x) + ' juta', 1]];
    $('hasil3').innerHTML = '<table><thead><tr><th><span class="kecil">Lingkar putih: pilihan paspor</span></th><th>Kamu</th><th>Paspor</th></tr></thead><tbody>' + baris.map(b => { const k = b[1](milik), l = b[1](pas), e = Math.abs(k - l) < 1e-9; return '<tr><td>' + b[0] + '</td><td' + (!b[3] && !e && k > l ? ' class="menang"' : '') + '>' + b[2](k) + '</td><td' + (!b[3] && !e && l > k ? ' class="menang"' : '') + '>' + b[2](l) + '</td></tr>'; }).join('') + '</tbody></table>';
  } else $('hasil3').innerHTML = '';
  $('t3').innerHTML = q.slice(0, 22).map(r => '<tr><td>' + r.s.id + '</td><td>' + nf(r.s.jarak) + '</td><td>' + nf(r.s.emisi, 1) + '</td><td>' + r.s.kondisi + '</td><td>' + nf(r.s.biaya, 1) + '</td><td>' + r.total + '</td><td>' + nf(r.skor, 1) + '</td><td>' + (r.tutup ? 'ditutup' : 'antre') + '</td></tr>').join('');
}
function ketuk(id) {
  const s = DAFTAR.find(x => x.id === id); let m = '';
  if (pilihan.has(id)) pilihan.delete(id);
  else {
    const sisa = dana() - jumlah(DAFTAR.filter(x => pilihan.has(x.id)), x => x.biaya);
    if (pilihan.size >= jatah()) m = 'Jatah kru sudah habis. Batalkan satu sumur dulu, atau tambah kru.';
    else if (s.biaya > sisa) m = 'Dana tinggal Rp' + nf(sisa) + ' juta, sedangkan ' + id + ' butuh Rp' + nf(s.biaya) + ' juta.';
    else pilihan.add(id);
  }
  antrean(m);
}
const gS = e => e.target.closest && e.target.closest('g.s');
$('c4').addEventListener('click', e => { const g = gS(e); if (g) { ketuk(g.dataset.id); } });
$('c4').addEventListener('keydown', e => { const g = gS(e); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); ketuk(g.dataset.id); } });
$('c4').addEventListener('pointermove', e => { const g = gS(e); if (!g || e.pointerType === 'touch') return tutupTip(); const s = DAFTAR.find(x => x.id === g.dataset.id); tampilTip('<b>' + s.id + ', kepala sumur ' + s.kondisi + '</b>' + nf(s.jarak) + ' m dari rumah<br>Gas ' + nf(s.emisi, 1) + ' g per jam<br>Biaya Rp' + nf(s.biaya, 1) + ' juta', e.clientX, e.clientY); });
$('c4').addEventListener('pointerleave', tutupTip);
$('banding').addEventListener('click', () => { bandingA = !bandingA; $('banding').textContent = bandingA ? 'Sembunyikan pilihan paspor' : 'Bandingkan dengan paspor'; antrean(); });
$('kosong').addEventListener('click', () => { pilihan.clear(); bandingA = false; $('banding').textContent = 'Bandingkan dengan paspor'; antrean(); });
['dana', 'kru'].forEach(k => $(k).addEventListener('input', () => {
  let m = ''; const urut = DAFTAR.filter(s => pilihan.has(s.id));
  while (urut.length && (urut.length > jatah() || jumlah(urut, s => s.biaya) > dana())) { pilihan.delete(urut.pop().id); m = 'Sebagian pilihanmu dibatalkan karena dana atau kru berkurang.'; }
  antrean(m);
}));

/* data sendiri: dibaca di perangkat, tidak dikirim */
const KOLOM = ['id', 'jarak', 'emisi', 'kondisi', 'biaya'];
function unduh(nama, teksnya) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + teksnya], { type: 'text/csv;charset=utf-8' })); a.download = nama; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
const angkaId = x => String(x).replace('.', ',');
function bacaCsv(t) {
  const baris = t.replace(/^\ufeff/, '').split(/\r?\n/).filter(b => b.trim()); if (baris.length < 2) throw 'Berkasnya kosong. Isi paling sedikit satu sumur di bawah baris judul kolom.';
  const p = (baris[0].match(/[;\t,]/) || [','])[0], sel = b => b.split(p).map(x => x.trim().replace(/^"|"$/g, '')), judul = sel(baris[0]).map(x => x.toLowerCase());
  const kurang = KOLOM.filter(k => !judul.includes(k)); if (kurang.length) throw 'Kolom ' + kurang.join(', ') + ' belum ada. Tambahkan di baris pertama, lalu unggah lagi.';
  if (baris.length > 501) throw 'Paling banyak 500 sumur sekali unggah. Berkas ini berisi ' + nf(baris.length - 1) + '.';
  const pakai = new Set();
  return baris.slice(1).map((b, i) => {
    const c = sel(b), v = k => c[judul.indexOf(k)] || '', n = k => { const x = parseFloat(p === ',' ? v(k) : v(k).replace(',', '.')); if (!isFinite(x) || x < 0 || (k === 'biaya' && x <= 0)) throw 'Baris ' + (i + 2) + ', kolom ' + k + ': isinya harus angka' + (k === 'biaya' ? ' di atas nol.' : ', nol atau lebih.'); return x; };
    const kondisi = v('kondisi').toLowerCase(); if (!['baik', 'retak', 'terbuka', 'bocor'].includes(kondisi)) throw 'Baris ' + (i + 2) + ', kolom kondisi: pilih baik, retak, terbuka, atau bocor.';
    const id = v('id').replace(/[^\w .\/-]/g, '').slice(0, 24); if (!id || pakai.has(id)) throw 'Baris ' + (i + 2) + ', kolom id: ' + (id ? id + ' sudah dipakai baris lain.' : 'belum diisi.'); pakai.add(id);
    return { id, jarak: n('jarak'), emisi: n('emisi'), kondisi, biaya: n('biaya') };
  });
}
function gantiData(d, m) { DAFTAR = d; pilihan.clear(); $('n-antre').textContent = nf(d.length); $('balikcsv').hidden = d === SUMUR; $('c4').setAttribute('aria-label', 'Peta ' + d.length + ' sumur' + (d === SUMUR ? ' contoh' : '')); $('pesan6').textContent = m; antrean(); }
$('berkas').addEventListener('change', async e => {
  const f = e.target.files[0]; if (!f) return;
  try { if (f.size > 1e6) throw 'Berkasnya lebih dari 1 MB. Sisakan lima kolom yang diminta saja.'; const d = bacaCsv(await f.text()); gantiData(d, d.length + ' sumur dari ' + f.name + ' sudah masuk peta. Urutannya ada di tabel dan bisa diunduh.'); }
  catch (x) { $('pesan6').textContent = typeof x === 'string' ? x : 'Berkas ini tidak bisa dibaca. Simpan ulang sebagai CSV, lalu coba lagi.'; }
  e.target.value = '';
});
$('balikcsv').addEventListener('click', () => gantiData(SUMUR, 'Peta kembali memakai 60 sumur contoh.'));
$('contohcsv').addEventListener('click', () => unduh('contoh-sumur.csv', KOLOM.join(';') + '\n' + SUMUR.map(s => [s.id, s.jarak, angkaId(s.emisi.toFixed(2)), s.kondisi, angkaId(s.biaya.toFixed(1))].join(';')).join('\n')));
$('urutcsv').addEventListener('click', () => unduh('urutan-penutupan.csv', 'urutan;id;jarak;emisi;kondisi;biaya;poin;skor;tahun_ini\n' + SL.antrean(DAFTAR, dana(), jatah()).map((r, i) => [i + 1, r.s.id, r.s.jarak, angkaId(r.s.emisi.toFixed(2)), r.s.kondisi, angkaId(r.s.biaya.toFixed(1)), r.total, angkaId(r.skor.toFixed(2)), r.tutup ? 'ditutup' : 'antre'].join(';')).join('\n')));

/* ------------------------------------------------------------ audit: tebak laporan */
const AUD = SUMUR.map(s => Object.assign({ s }, SL.skorAudit(s.lapor)));
const saran = new Set(AUD.slice().sort((a, b) => b.skor - a.skor).slice(0, 6).map(r => r.s.id));
const tanda = new Set(); let buka = false, lihat = SUMUR[0].id;
$('kisi').innerHTML = SUMUR.map(s => {
  const mx = Math.max(...s.lapor), d = s.lapor.map((v, i) => (i ? 'L' : 'M') + (6 + 88 * i / 23).toFixed(1) + ' ' + (84 - 70 * v / mx).toFixed(1)).join('');
  return '<button type="button" data-id="' + s.id + '" aria-pressed="false" aria-label="Laporan ' + s.id + '"><svg viewBox="0 0 100 92" preserveAspectRatio="none" aria-hidden="true"><path d="' + d + '" pathLength="1" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linejoin="round"/></svg><span class="hsl" hidden></span></button>';
}).join('');
function lup() {
  const r = AUD.find(x => x.s.id === lihat), y = r.s.lapor, svg = $('c5'), [W, H] = ukur(svg), p = { l: 42, r: 8, t: 10, b: 24 };
  const sc = skala(0, Math.max(...y), 3), X = i => p.l + (W - p.l - p.r) * i / 23, Y = v => H - p.b - (H - p.t - p.b) * v / sc.hi;
  $('lupjud').textContent = r.s.id + ', barel per hari';
  let g = '';
  for (let v = 0; v <= sc.hi + 1e-9; v += sc.step) g += garis(p.l, Y(v), W - p.r, Y(v)) + teks(p.l - 8, Y(v) + 5, nf(v, sc.step < .1 ? 2 : sc.step < 1 ? 1 : 0), 'text-anchor="end"');
  [1, 6, 12, 18, 24].forEach(b => { g += teks(X(b - 1), H - 5, b === 1 ? 'bulan 1' : b, 'text-anchor="' + (b === 1 ? 'start' : b === 24 ? 'end' : 'middle') + '"'); });
  const curang = r.s.modus !== 'jujur';
  if (buka && saran.has(lihat)) g += garis(X(r.bulan - 1.5), p.t, X(r.bulan - 1.5), H - p.b, 'stroke="currentColor" stroke-width="3" stroke-dasharray="6 5"');
  g += '<path d="' + y.map((v, i) => (i ? 'L' : 'M') + X(i) + ' ' + Y(v)).join('') + '" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round"/>';
  svg.innerHTML = g;
  $('lupket').textContent = !buka ? 'Arahkan ke kotak untuk memperbesar, ketuk untuk menandai.' : (curang ? (r.s.modus === 'mendadak' ? 'Dipotong 35% di tengah jalan.' : 'Dipotong 35% sejak bulan pertama.') : 'Laporan ini jujur.') + (saran.has(lihat) ? ' Program menyarankan audit karena turun mendadak sekitar bulan ' + r.bulan + '.' : ' Program tidak menandainya.');
  svg.onpointermove = e => { const b = svg.getBoundingClientRect(), i = clamp(Math.round((e.clientX - b.left - p.l) / (W - p.l - p.r) * 23), 0, 23); tampilTip('<b>Bulan ' + (i + 1) + '</b>' + nf(y[i], 2) + ' barel per hari', e.clientX, e.clientY); };
  svg.onpointerleave = tutupTip;
}
function audit(pesan) {
  const kisi = $('kisi'); kisi.classList.toggle('buka', buka);
  kisi.querySelectorAll('button').forEach(b => {
    const s = SUMUR.find(x => x.id === b.dataset.id), c = s.modus !== 'jujur', t = tanda.has(s.id), h = b.querySelector('.hsl');
    b.setAttribute('aria-pressed', String(t)); b.classList.toggle('curang', buka && c);
    h.hidden = !(buka && (c || t)); h.textContent = c ? 'dipotong' : 'jujur';
    b.setAttribute('aria-label', 'Laporan ' + s.id + (t ? ', ditandai' : '') + (buka ? (c ? ', dipotong' : ', jujur') : ''));
  });
  const kena = SUMUR.filter(s => s.modus !== 'jujur' && tanda.has(s.id)).length, prog = SUMUR.filter(s => s.modus !== 'jujur' && saran.has(s.id)).length;
  $('pesan4').textContent = pesan || (buka ? 'Kamu menemukan ' + kena + ' dari 6. Program menemukan ' + prog + ' dari 6. Dua sisanya dipotong sejak awal, jadi garisnya tetap mulus.' : tanda.size + ' dari 6 sudah ditandai.');
  $('kunci').disabled = buka;
  lup();
}
$('kisi').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; lihat = b.dataset.id; let m = '';
  if (!buka) { if (tanda.has(lihat)) tanda.delete(lihat); else if (tanda.size >= 6) m = 'Sudah enam. Batalkan satu dulu kalau mau mengganti.'; else tanda.add(lihat); }
  audit(m);
});
$('kisi').addEventListener('pointerover', e => { const b = e.target.closest('button'); if (b && e.pointerType !== 'touch' && b.dataset.id !== lihat) { lihat = b.dataset.id; lup(); } });
$('kisi').addEventListener('focusin', e => { const b = e.target.closest('button'); if (b) { lihat = b.dataset.id; lup(); } });
$('kunci').addEventListener('click', () => { buka = true; audit(); });
$('ulang4').addEventListener('click', () => { buka = false; tanda.clear(); audit(); });

/* ------------------------------------------------------------ kolom sumur, kedalaman, semen */
const DALAM = 150, kolom = $('kolom');
let semenKini = 0, semenJalan = 0;
function tinggiSemen(pct) {
  cancelAnimationFrame(semenJalan);
  const el = $('semen'), dari = semenKini, t0 = performance.now();
  document.body.classList.toggle('lunas', pct === 100);
  if (diam || pct === 0) { semenKini = pct; el.style.height = pct + '%'; return; }
  const jalan = t => { const f = clamp((t - t0) / 900, 0, 1); semenKini = dari + (pct - dari) * f; el.style.height = semenKini + '%'; if (f < 1) semenJalan = requestAnimationFrame(jalan); };
  semenJalan = requestAnimationFrame(jalan);
}
$('semenkan').addEventListener('click', () => {
  const selesai = () => { W1.cicil = true; W1.tutup = true; document.body.classList.add('lunas'); semenKini = 100; $('semen').style.height = '100%'; tandaiMode(); $('yr').value = R1.tec; paspor(); W1.t = R1.tec; gambarSumur(); $('timba').focus({ preventScroll: true }); };
  if (R1.legacy) { $('f1').reset(); paspor(); }
  const tuju = keP(HABIS + .04);
  if (diam) { scrollTo(0, tuju); requestAnimationFrame(() => requestAnimationFrame(selesai)); return; }
  const y0 = scrollY, H = kolom.offsetHeight, atas = kolom.offsetTop, t0 = performance.now(), lama = 6500;
  let batal = false; const stop = () => { batal = true; };
  addEventListener('wheel', stop, { once: true, passive: true }); addEventListener('touchstart', stop, { once: true, passive: true }); addEventListener('keydown', stop, { once: true });
  document.documentElement.style.scrollBehavior = 'auto';
  const jalan = t => {
    const f = clamp((t - t0) / lama, 0, 1), e = f < .5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2;
    if (!batal) scrollTo(0, tuju + (y0 - tuju) * (1 - e));
    const muka = tuju + (y0 - tuju) * (1 - e) + innerHeight * (.45 + .55 * f);
    semenKini = clamp(100 * (H + atas - muka) / H, 0, 100); $('semen').style.height = semenKini + '%';
    if (f < 1) requestAnimationFrame(jalan); else { document.documentElement.style.scrollBehavior = ''; selesai(); }
  };
  requestAnimationFrame(jalan);
});
const TERANG = ['antrean', 'audit', 'dasar'];
function susunKolom() {
  const g = elP.offsetTop + elP.offsetHeight - 4, H = document.body.offsetHeight - g;
  kolom.style.top = g + 'px'; kolom.style.height = H + 'px';
  let s = '';
  for (let d = 10; d < DALAM; d += 10) {
    const y = H * d / DALAM, abs = g + y; let t = false;
    TERANG.forEach(id => { const e = $(id); if (abs >= e.offsetTop - 4 && abs < e.offsetTop + e.offsetHeight - 24) t = true; });
    s += '<span class="' + (t ? 'terang' : '') + '" style="top:' + y + 'px">' + d + '</span>';
  }
  $('tik').innerHTML = s; adegan();
}
const bagian = ['semua', 'paspor', 'tangga', 'antrean', 'audit', 'dasar'];
function gulir() {
  const y = scrollY + innerHeight * .52 + 60, d = clamp((y - kolom.offsetTop) / kolom.offsetHeight * DALAM, 0, DALAM);
  $('dalam').textContent = Math.round(d) + ' m';
  let kini = ''; bagian.forEach(id => { if ($(id).offsetTop <= scrollY + innerHeight * .4) kini = id; });
  document.querySelectorAll('.bar a').forEach(a => { if (a.hash === '#' + kini) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
}
/* satu putaran untuk semua adegan gulir */
const buku = document.querySelector('.buku'), kisiEl = $('kisi');
function adegan() {
  gulir();
  const p = clamp((scrollY + 46 - elP.offsetTop) / tinggiGulir(), 0, 1); if (p !== P1) adeganSumur(p);
  adeganTitik(); adeganTutup();
  const b = buku.getBoundingClientRect(); buku.style.setProperty('--buka', diam ? 1 : clamp((innerHeight * .98 - b.top) / (innerHeight * .5), 0, 1).toFixed(3));
  const k = kisiEl.getBoundingClientRect(); kisiEl.style.setProperty('--garis', diam ? 1 : clamp((innerHeight * .95 - k.top) / (innerHeight * .6), 0, 1).toFixed(3));
}
let minta = 0;
addEventListener('scroll', () => { if (!minta) minta = requestAnimationFrame(() => { minta = 0; adegan(); }); }, { passive: true });

/* ------------------------------------------------------------ dasar: menutup satu sumur, langkah demi langkah */
const NOTA = [['Survei dan uji gas', 2, 0], ['Kru mencabut pipa', 5.3, 1], ['Semen', 5.4, 2], ['Pompa semen dan angkutan', 10, 2], ['Pengawas dan laporan', 5, 3], ['Potong kepala, pelat', 2, 4], ['Pemulihan tanah', 15, 5], ['Penanaman', 3, 5], ['Cadangan 25%', 11.925, 5]];
$('nota').innerHTML = NOTA.map(n => '<tr><td>' + n[0] + '</td><td>' + nf(n[1], 1) + '</td></tr>').join('');
const barisNota = [...$('nota').children];
{
  const Y = 170, D = 540, l = 188, r = 232; let g = '';
  const lap = [[Y, 238, '#2c6b4e'], [238, 330, '#3f7f56'], [330, 436, '#2c6b4e'], [436, 560, '#1f5a43']];
  lap.forEach(([a, b, isi], k) => {
    const p = [[-4, a], [424, a], [424, b + 4], [-4, b + 4]]; let d = '';
    for (let y = a + 14; y < b - 4; y += [19, 15, 21, 12][k]) for (let x = 6 + acak() * 24; x < 410; x += [34, 46, 24, 40][k] + acak() * 14) { if (x > 150 && x < 246) continue; d += k === 2 ? pahat(x, y, 7, goyang(1), 2.6) : pahat(x, y, [15, 30, 0, 34][k], [goyang(.7), 0, 0, 0][k], [2.6, 1.5, 0, 1.2][k]); }
    g += bidang(p, isi, 1.2, 44) + satu(d, [PUCUK, MUDA, MUDA, TENGAH][k]);
  });
  g += '<g id="i-noda">' + satu(potong([[120, Y], [300, Y], [282, Y + 30], [240, Y + 48], [176, Y + 44], [136, Y + 26]], 3, 18), PEKAT) + '</g>';
  let bio = ''; for (let i = 0; i < 46; i++) bio += pahat(126 + acak() * 168, Y + 6 + acak() * 32, 6, goyang(1.5), 2.2);
  g += '<g id="i-bio">' + satu(potong([[116, Y - 1], [304, Y - 1], [284, Y + 32], [240, Y + 50], [174, Y + 46], [132, Y + 28]], 2, 18), MUDA) + satu(bio, PEKAT) + '</g>';
  /* lubang, semen, pipa */
  g += '<rect x="' + (l - 6) + '" y="' + (Y - 20) + '" width="' + (r - l + 12) + '" height="' + (D - Y + 20) + '" fill="' + KERTAS + '" id="i-selubung"/><rect x="' + l + '" y="' + (Y - 20) + '" width="' + (r - l) + '" height="' + (D - Y + 14) + '" fill="' + PEKAT + '"/>';
  let kr = ''; for (let i = 0; i < 60; i++) kr += pahat(l + 4 + acak() * 34, Y + 6 + acak() * (D - Y - 14), 5, goyang(1.5), 1.5);
  g += '<clipPath id="k-semen"><rect id="i-semen" x="' + l + '" width="' + (r - l) + '" y="' + D + '" height="0"/></clipPath><g clip-path="url(#k-semen)"><rect x="' + l + '" y="' + (Y - 20) + '" width="' + (r - l) + '" height="' + (D - Y + 14) + '" fill="#b9cba0"/>' + satu(kr, '#6c8a68') + '</g>';
  g += '<clipPath id="k-pipa"><rect x="0" y="-60" width="420" height="' + (D + 50) + '"/></clipPath><g clip-path="url(#k-pipa)"><g id="i-pipa">' + balok(210, 30, 210, D - 14, 12, KERTAS, .3) + [90, 180, 270, 360, 450].map(y => balok(201, y, 219, y, 9, KERTAS, .3)).join('') + '</g></g>';
  g += '<g id="i-uji">' + balok(210, 20, 210, 150, 5, KERTAS, .4) + bidang([[198, 128], [222, 128], [222, 150], [198, 150]], KERTAS, .6) + '</g>';
  g += '<g id="i-tripod">' + balok(210, 12, 128, Y, 9, KERTAS) + balok(210, 12, 292, Y, 9, KERTAS) + balok(158, 104, 262, 104, 6, KERTAS) + '</g><g id="i-gas">' + [0, 1, 2].map(i => '<path d="M' + (194 + i * 16) + ' 146q-9-11 0-22t0-22t0-22" fill="none" stroke="' + PUCUK + '" stroke-width="4" stroke-linecap="round"/>').join('') + '</g>';
  /* dua orang kru */
  const orang = (x, s) => { const q = (a, b) => [x + a * s, Y + b]; return '<g>' + bidang([q(-9, 0), q(-3, 0), q(0, -26), q(4, 0), q(10, 0), q(9, -58), q(-8, -58)], KERTAS, .7, 40) + balok(...q(4, -52), ...q(26, -34), 6, KERTAS, .5) + '<circle cx="' + x + '" cy="' + (Y - 67) + '" r="8" fill="' + KERTAS + '"/>' + satu('M' + (x - 11) + ' ' + (Y - 68) + 'q1-13 11-13t11 13z', PUCUK) + '</g>'; };
  g += '<g id="i-kru">' + orang(76, 1) + orang(352, -1) + '</g>';
  g += '<g id="i-pelat">' + balok(210, Y + 4, 210, Y - 56, 9, KERTAS, .6) + bidang([[166, Y - 124], [254, Y - 124], [254, Y - 52], [166, Y - 52]], KERTAS, 1) + '<text x="210" y="' + (Y - 80) + '" text-anchor="middle" style="font:900 27px var(--kepala)" fill="' + TUA + '">LUNAS</text></g>';
  g += '<g id="i-tanam">' + [92, 132, 292, 330, 374].map((x, i) => { let d = ''; [-2.7, -2.2, -1.57, -.95, -.45].forEach(a => { d += pahat(x, Y + 2, 34 + (i % 2) * 14, a, 5); }); return '<g style="transform-origin:' + x + 'px ' + Y + 'px">' + satu(d, PUCUK) + '</g>'; }).join('') + '</g>';
  $('irisan').innerHTML = g;
  const geserY = (id, y) => $(id).setAttribute('transform', 'translate(0 ' + y.toFixed(1) + ')'), lihatkan = (id, o) => { $(id).style.opacity = o; };
  let lama = '';
  window.adeganTutup = () => {
    const k = TAHAP6.map(el => masuk(el, .95, .5)), kunci = k.join(); if (kunci === lama) return; lama = kunci;
    lihatkan('i-gas', 1 - clamp(k[2] * 1.6, 0, 1));
    geserY('i-pipa', -560 * lembut(k[1])); lihatkan('i-pipa', k[1] >= 1 ? 0 : 1);
    const h = (D - Y + 14) * k[2]; $('i-semen').setAttribute('y', D - h); $('i-semen').setAttribute('height', h);
    lihatkan('i-uji', k[3] > 0 && k[4] < .4 ? 1 : 0); geserY('i-uji', -120 * (1 - lembut(clamp(k[3] * 1.4, 0, 1))));
    geserY('i-tripod', -240 * lembut(k[4])); lihatkan('i-tripod', 1 - clamp(k[4] * 1.3 - .3, 0, 1));
    $('i-pelat').style.transformOrigin = '210px ' + Y + 'px'; $('i-pelat').style.transform = 'scaleY(' + lembut(clamp(k[4] * 1.6 - .6, 0, 1)) + ')';
    lihatkan('i-noda', 1 - k[5]); lihatkan('i-bio', k[5]);
    [...$('i-tanam').children].forEach((e, i) => { e.style.transform = 'scale(' + lembut(clamp(k[5] * 1.8 - .5 - i * .06, 0, 1)) + ')'; });
    let tot = 0; NOTA.forEach((n, i) => { const f = clamp(k[n[2]] * 1.3, 0, 1); tot += n[1] * f; barisNota[i].classList.toggle('ada', f > .15); });
    const kini = Math.max(0, k.filter(x => x > .15).length - 1); NOTA.forEach((n, i) => barisNota[i].classList.toggle('kini', n[2] === kini));
    $('nota-total').textContent = 'Rp' + nf(tot, 1) + ' juta';
  };
}
/* cek silang biaya: hasil model/cek_silang_program_nyata.py */
function gambarWajar() {
  const svg = $('c6'), [W, H] = ukur(svg), X = v => 4 + (W - 8) * v / 215, y = 96, sm = W < 520; let g = '<defs><pattern id="arsir2" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="2.6" height="8" fill="' + TENGAH + '"/></pattern></defs>';
  g += '<rect x="' + X(30) + '" y="' + (y - 13) + '" width="' + (X(209) - X(30)) + '" height="26" fill="url(#arsir2)"/>' + garis(X(0), y, X(215), y, 'stroke="currentColor" stroke-width="3"');
  [0, 50, 100, 150, 200].forEach(v => { g += garis(X(v), y, X(v), y + 20) + teks(X(v), y + 38, v ? nf(v) : 'Rp0 juta', v ? 'text-anchor="middle"' : ''); });
  g += teks(X(209), y + 62, (sm ? 'arsiran: rentang Rp30 sampai 209 juta' : 'arsiran: rentang asumsi konversi, Rp30 sampai 209 juta'), 'text-anchor="end"');
  [[43, 1964], [77, 4513]].forEach(([v, n], i) => { g += '<circle cx="' + X(v) + '" cy="' + y + '" r="9" fill="' + PUCUK + '"/>' + teks(X(v) + (i ? -6 : 6), y - 22, 'Rp' + v + ' juta', 'text-anchor="' + (i && sm ? 'start' : i ? 'start' : 'end') + '" class="t"'); });
  g += garis(X(59.6), y - 58, X(59.6), y + 13, 'stroke="currentColor" stroke-width="5"') + teks(X(59.6) + 10, y - 50, 'target Rp60 juta', 'class="t"');
  svg.innerHTML = g;
}

/* tautan paspor: buka lagi sumur yang sama */
function bacaTautan() {
  new URLSearchParams(location.search).forEach((v, k) => { if (!KUNCI.includes(k)) return; const e = $(k); if (e.type === 'text') e.value = v.replace(/[^\w .\/-]/g, '').slice(0, 16) || e.defaultValue; else if (isFinite(parseFloat(v))) e.value = clamp(parseFloat(v), +e.min, k === 'yr' ? 80 : +e.max); if (k === 'yr') { e.max = 80; e.value = v; } });
}

/* pola tanah untuk tiap lapisan: makin dalam makin pekat */
function polaTanah(jenis, isi) {
  const n = 420; let d = '';
  const tiap = (dx, dy, f) => { for (let y = dy / 2, b = 0; y < n - 6; y += dy, b++) for (let x = 8 + (b % 2) * dx / 2; x < n - dx * .6; x += dx) f(x + goyang(dx * .22), y + goyang(dy * .22)); };
  if (jenis === 0) tiap(60, 52, (x, y) => { d += pahat(x, y, 16 + acak() * 10, goyang(1.4), 3.2); });
  if (jenis === 1) tiap(70, 34, (x, y) => { d += pahat(x, y, 34 + acak() * 12, goyang(.08), 1.8); });
  if (jenis === 2) tiap(34, 30, (x, y) => { d += pahat(x, y, 7, goyang(1.5), 2.6); });
  if (jenis === 3) tiap(96, 24, (x, y) => { d += pahat(x, y, 50 + acak() * 26, 0, 1.5); });
  if (jenis === 4) tiap(40, 36, (x, y) => { d += pahat(x, y, 9, goyang(1.5), 4); });
  return 'url("data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="' + n + '" height="' + n + '"><path d="' + d + '" fill="' + isi + '"/></svg>') + '")';
}
[['semua', 0, '#b2d17f'], ['paspor', 1, '#97c172'], ['tangga', 2, '#7fb165'], ['antrean', 3, '#20594a'], ['audit', 1, '#194b3b'], ['dasar', 4, '#103426']].forEach(([id, j, isi]) => { $(id).style.backgroundImage = polaTanah(j, isi); });
document.querySelectorAll('.lapis:not(#permukaan)').forEach((el, k) => {
  let d = 'M0 28V16'; for (let i = 1; i <= 48; i++) d += 'L' + i * 30 + ' ' + (13 + 8 * Math.sin(i * .85 + k * 2) + 4 * Math.sin(i * 2.05 + k) + goyang(2)).toFixed(1);
  el.insertAdjacentHTML('afterbegin', '<svg class="tepi-lapis" viewBox="0 0 1440 28" preserveAspectRatio="none" aria-hidden="true"><path d="' + d + 'V28z" fill="' + getComputedStyle(el).backgroundColor + '"/></svg>');
});

bacaTautan(); paspor(); bagiTitik(); kabupaten(); antrean(); audit(); gambarWajar(); susunKolom();
let lebarLama = innerWidth;
addEventListener('resize', () => { if (innerWidth !== lebarLama) { lebarLama = innerWidth; gambarSaldo(+$('yr').value); kabupaten(); antrean(); lup(); gambarWajar(); } susunTitik(); susunKolom(); });
new ResizeObserver(susunKolom).observe(document.querySelector('main'));
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { susunKolom(); gambarTitik(); if (location.hash && location.search) { const e = document.querySelector('#paspor'); if (location.hash === '#paspor') e.scrollIntoView({ behavior: 'instant' }); } });
}
