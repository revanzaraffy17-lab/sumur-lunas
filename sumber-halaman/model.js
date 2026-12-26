// Model kalkulator Sumur Lunas. Fungsi murni tanpa DOM, sama dengan skrip Python tim:
// data/model_dana.py (satu sumur) dan data/monte_carlo_basis_pungutan.py (satu kabupaten,
// satu jalur nilai tengah, bukan Monte Carlo). Tahun ke-1 = 2027; tutup paksa akhir 2029.
var SL = (function () {
  var frac = function (x) { return x - Math.floor(x); };
  function invNorm(p) {
    var a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.3577518672690, -30.66479806614716, 2.506628277459239],
        b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572],
        c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783],
        d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
    var q, r;
    if (p < 0.02425) {
      q = Math.sqrt(-2 * Math.log(p));
      return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
    }
    if (p <= 1 - 0.02425) {
      q = p - 0.5; r = q * q;
      return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
    }
    q = Math.sqrt(-2 * Math.log(1 - p));
    return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  function prodYear(q0, a, t) { return 365 * q0 * (Math.exp(-a * (t - 1)) - Math.exp(-a * t)) / a; }

  // Satu sumur. p: q0 (bph), D (penurunan/tahun, pecahan), icp (USD/barel), kurs (Rp/USD),
  // cost (Rp juta), tarif (pecahan ICP), r (bunga), qec (batas ekonomis bph), serah (rasio serah)
  function sumur(p) {
    var a = -Math.log(1 - p.D), price = p.icp * p.kurs, levyBbl = p.tarif * price;
    var legacy = p.q0 <= p.qec;
    var tec = legacy ? 0 : Math.max(1, Math.ceil(Math.log(p.q0 / p.qec) / a));
    var S = 0, rows = [];
    for (var t = 1; t <= tec; t++) {
      var Q = prodYear(p.q0, a, t);
      S = S * (1 + p.r) + levyBbl * Q * Math.pow(1 + p.r, 0.5);
      rows.push({ t: t, Q: Q, rate: p.q0 * Math.exp(-a * t), levy: levyBbl * Q, S: S, rl: S / (p.cost * 1e6) });
    }
    return {
      legacy: legacy, tec: tec, levyBbl: levyBbl, rows: rows, saldo: S,
      coverage: S / (p.cost * 1e6), gap: p.cost * 1e6 - S,
      penambangBbl: 0.70 * price, marginPct: 0.10 * p.serah - p.tarif
    };
  }

  // Satu kabupaten, satu jalur nilai tengah. p: N, meanQ, sigma, dmin, dmax, cost (Rp juta),
  // icp, kurs, r, fFail, u (porsi produksi tak terukur), closeYear,
  // policy: 'TL' (Tangga Lunas, membaca gelombang penutupan 2029), 'TL6' (tanpa membaca gelombang), 'T5', 'T8'.
  // manual: 30 tarif pilihan pengguna (pecahan ICP), menggantikan policy bila diisi.
  // taksir: taksiran biaya gelombang dibagi biaya sebenarnya (1 = tepat).
  function kabupaten(p) {
    var Mn = 4000, Y = 30, sc = p.N / Mn, mu = Math.log(p.meanQ) - p.sigma * p.sigma / 2;
    var prod = new Float64Array(Y), close = new Float64Array(Y), projRem = new Float64Array(Y), remLiab = new Float64Array(Y);
    var legN = 0, legCost = 0, futCost = 0, Q = new Float64Array(Y), suf = new Float64Array(Y + 1);
    for (var i = 0; i < Mn; i++) {
      var q0 = Math.exp(mu + p.sigma * invNorm((i + 0.5) / Mn));
      var D = p.dmin + (p.dmax - p.dmin) * frac((i + 1) * 0.6180339887498949);
      var uc = Math.min(Math.max(frac((i + 1) * 0.7548776662466927), 1e-6), 1 - 1e-6);
      var cost = p.cost * 1e6 * Math.exp(-0.045 + 0.3 * invNorm(uc));
      if (q0 <= 0.1) { legN++; legCost += cost; continue; }
      futCost += cost;
      var a = -Math.log(1 - D);
      var tec = Math.min(Y, Math.max(1, Math.ceil(Math.log(q0 / 0.1) / a)));
      var fail = frac((i + 1) * 0.5698402909980532) < p.fFail;
      var tc = fail ? Math.min(tec, p.closeYear) : tec;
      for (var t = 0; t < Y; t++) Q[t] = t < tec ? prodYear(q0, a, t + 1) : 0;
      for (t = 0; t < tc; t++) prod[t] += Q[t];
      close[tc - 1] += cost;
      suf[Y] = 0;
      for (t = Y - 1; t >= 0; t--) suf[t] = suf[t + 1] + Q[t];
      for (t = 0; t < Y; t++) if (tc > t + 1) { projRem[t] += suf[t + 1]; remLiab[t] += cost; }
    }
    for (t = 0; t < Y; t++) { prod[t] *= sc; close[t] *= sc; projRem[t] *= sc; remLiab[t] *= sc; }
    var full = p.icp * p.kurs, price = full * (1 - p.u);
    var rate = p.policy === 'T8' ? 0.08 : 0.05, bal = 0, minBal = 0, levyTot = 0, valTot = 0, atCap = 0, rows = [];
    for (t = 0; t < Y; t++) {
      if (p.manual) rate = p.manual[t];
      bal = bal > 0 ? bal * (1 + p.r) : bal;
      var levy = rate * price * prod[t];
      bal += levy - close[t];
      minBal = Math.min(minBal, bal);
      levyTot += levy; valTot += full * prod[t];
      if (rate >= 0.08 - 1e-9 && prod[t] > 0) atCap++;
      rows.push({ year: 2027 + t, rate: rate, bal: bal, levy: levy, close: close[t], rl: remLiab[t] > 0 ? bal / remLiab[t] : null });
      if ((p.policy === 'TL' || p.policy === 'TL6') && remLiab[t] > 0) {
        var rlp = (bal + rate * price * projRem[t]) / remLiab[t];
        if (p.policy === 'TL' && t < p.closeYear - 1) {
          var jatuh = 0, masuk = 0;
          for (var j = t + 1; j < p.closeYear; j++) { jatuh += close[j]; masuk += prod[j]; }
          jatuh *= p.taksir === undefined ? 1 : p.taksir;
          if (jatuh > 0) rlp = Math.min(rlp, (bal + rate * price * masuk) / jatuh);
        }
        if (rlp < 1) rate = Math.min(0.08, Math.round((rate + 0.01) * 100) / 100);
        else if (rlp > 1.2) rate = Math.max(0.05, Math.round((rate - 0.01) * 100) / 100);
      }
    }
    return {
      rows: rows, talangan: Math.max(0, -minBal), noDeficit: minBal >= 0, saldoAkhir: bal,
      rl2029: rows[p.closeYear - 1].rl, tarifEfektif: valTot > 0 ? levyTot / valTot : 0, tahunDi8: atCap,
      legN: Math.round(legN * sc), legShare: legN / Mn, legCost: legCost * sc, futCost: futCost * sc,
      bphAwal: prod[0] / 365
    };
  }

  // ---------------------------------------------------------------- antrean penutupan
  // Poin 0-3 per ukuran. Batas emisi 3,4 dan 9,0 g CH4 per jam = ambang impas pada biaya
  // Rp59,6 juta; batas jarak dan bobot kondisi adalah usulan yang bisa diubah.
  function poin(s) {
    return {
      jarak: s.jarak < 50 ? 3 : s.jarak < 150 ? 2 : s.jarak < 500 ? 1 : 0,
      emisi: s.emisi >= 9 ? 3 : s.emisi >= 3.4 ? 2 : s.emisi >= 1 ? 1 : 0,
      kondisi: { bocor: 3, terbuka: 2, retak: 1, baik: 0 }[s.kondisi]
    };
  }
  function antrean(sumur, dana, kapasitas) {
    var sisa = dana, n = 0;
    return sumur.map(function (s) {
      var k = poin(s), total = k.jarak + k.emisi + k.kondisi;
      return { s: s, k: k, total: total, skor: total / (s.biaya / 59.6) };
    }).sort(function (a, b) { return b.skor - a.skor || a.s.biaya - b.s.biaya; }).map(function (r) {
      r.tutup = r.total > 0 && n < kapasitas && r.s.biaya <= sisa;
      if (r.tutup) { sisa -= r.s.biaya; n++; }
      return r;
    });
  }

  // ---------------------------------------------------------------- daftar audit
  // Skor = penurunan mendadak terbesar terhadap garis Arps sumur itu sendiri (uji titik ubah
  // pada logaritma produksi bulanan). Sama dengan uji_audit_laporan.py.
  function skorAudit(lapor) {
    var B = lapor.length, y = lapor.map(Math.log), tb = (B - 1) / 2, stt = 0, i, c;
    for (i = 0; i < B; i++) stt += (i - tb) * (i - tb);
    function sisa(v) {
      var mv = 0, b = 0;
      for (i = 0; i < B; i++) mv += v[i] / B;
      for (i = 0; i < B; i++) b += (i - tb) * v[i] / stt;
      return v.map(function (x, k) { return x - mv - b * (k - tb); });
    }
    var ry = sisa(y), best = -Infinity, bulan = 0;
    for (c = 4; c < B - 3; c++) {
      var h = [], dot = 0, nn = 0;
      for (i = 0; i < B; i++) h.push(i >= c ? 1 : 0);
      h = sisa(h);
      for (i = 0; i < B; i++) { dot += ry[i] * h[i]; nn += h[i] * h[i]; }
      var z = -dot / Math.sqrt(nn);
      if (z > best) { best = z; bulan = c + 1; }
    }
    return { skor: best, bulan: bulan };
  }

  // ---------------------------------------------------------------- 60 sumur sintetis
  function contoh() {
    var x = 20261224;
    var u = function () { x = (x * 16807) % 2147483647; return Math.min(1 - 1e-6, Math.max(1e-6, x / 2147483647)); };
    var out = [];
    for (var i = 0; i < 60; i++) {
      var q0 = Math.max(0.12, Math.exp(-1.6 + 1.0 * invNorm(u()))), D = 0.05 + 0.25 * u(), a = -Math.log(1 - D) / 12;
      var kd = u(), modus = [7, 19, 33, 48].indexOf(i) >= 0 ? 'mendadak' : [12, 41].indexOf(i) >= 0 ? 'sejak awal' : 'jujur';
      var lapor = [], mulai = 9 + Math.floor(u() * 8);
      for (var t = 0; t < 24; t++) {
        var q = q0 * Math.exp(-a * t) * Math.exp(0.12 * invNorm(u()));
        if (modus === 'sejak awal' || (modus === 'mendadak' && t >= mulai)) q *= 0.65;
        lapor.push(q);
      }
      out.push({
        id: 'CTH-' + ('00' + (i + 1)).slice(-3), jarak: Math.round(Math.exp(Math.log(180) + 1.0 * invNorm(u()))),
        emisi: Math.exp(0.4 + 1.5 * invNorm(u())), kondisi: kd < 0.12 ? 'bocor' : kd < 0.35 ? 'terbuka' : kd < 0.65 ? 'retak' : 'baik',
        biaya: 46.8 * Math.exp(-0.045 + 0.3 * invNorm(u())), lapor: lapor, modus: modus
      });
    }
    return out;
  }
  return { sumur: sumur, kabupaten: kabupaten, invNorm: invNorm, poin: poin, antrean: antrean, skorAudit: skorAudit, contoh: contoh };
})();
if (typeof module !== 'undefined') module.exports = SL;
