"""Gabungkan pustaka QR Code for JavaScript (Kazuhiko Arase, lisensi MIT; salinan
dari paket qrcode-terminal) menjadi satu skrip tanpa require, untuk disisipkan ke
kalkulator. Jalankan: python3 bundle_qr.py <folder vendor/QRCode> <keluaran.js>"""
import sys, pathlib
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
names = ['QRMode', 'QRErrorCorrectLevel', 'QRMaskPattern', 'QRMath', 'QRPolynomial',
         'QRBitBuffer', 'QR8bitByte', 'QRRSBlock', 'QRUtil', 'index']
parts = ["/* QR Code for JavaScript, Copyright (c) 2009 Kazuhiko Arase, MIT license.\n"
         "   The word \"QR Code\" is a registered trademark of DENSO WAVE INCORPORATED. */\n"
         "var QRLIB=(function(){var defs={},cache={};\n"
         "function req(n){n=n.replace('./','').replace('.js','');if(cache[n])return cache[n].exports;"
         "var m={exports:{}};cache[n]=m;defs[n](m,m.exports,req);return m.exports;}\n"]
for n in names:
    code = (src / f'{n}.js').read_text(encoding='utf-8')
    parts.append(f"defs['{n}']=function(module,exports,require){{\n{code}\n}};\n")
parts.append("return {QRCode:req('index'),ECL:req('QRErrorCorrectLevel')};})();\n")
out.write_text(''.join(parts), encoding='utf-8')
print(out, sum(len(p) for p in parts), 'chars')
