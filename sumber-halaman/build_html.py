"""Rakit halaman: template.html + style.css + fonts.css + qr_bundle.js + model.js + app.js -> ../index.html
Jalankan dari folder sumber-halaman: python3 build_html.py"""
import pathlib
here = pathlib.Path(__file__).parent
baca = lambda n: (here / n).read_text(encoding='utf-8')
out = baca('template.html')
for tanda, nama in (('/*FONTS*/', 'fonts.css'), ('/*STYLE*/', 'style.css'), ('/*QR_LIB*/', 'qr_bundle.js'),
                    ('/*MODEL*/', 'model.js'), ('/*APP*/', 'app.js')):
    isi = baca(nama)
    assert out.count(tanda) == 1, tanda
    assert '</script' not in isi.lower() and '</style' not in isi.lower(), nama
    if nama != 'qr_bundle.js':
        assert not [c for c in '\u2013\u2014\u2012\u2015\u2212' if c in isi], nama
    out = out.replace(tanda, isi)
dest = here.parent / 'index.html'
dest.write_text(out, encoding='utf-8')
print(dest, len(out), 'karakter')
