"""(2 ene 2027) las fotos grandes de Apple (1920 × 1440), que son las que se parecen al vídeo de un cliente; las de siempre son de 640 × 480. El paquete pesa muchos gigas: se baja el índice y, de cada foto elegida, solo su trozo."""
import io, os, struct, sys, zlib, time, zipfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
LADO = 1280


def tramo(url, a, b):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}"}), timeout=60) as r:
                if r.status != 206: raise OSError(f"no da trozos ({r.status})")
                return r.read()
        except OSError:
            if k == 3: raise
            time.sleep(3 * (k + 1))


class Lejos(io.RawIOBase):
    """el paquete, leído a distancia: solo lo que pide zipfile para el índice"""
    def __init__(s, url):
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r: s.n = int(r.headers["Content-Length"])
        s.url, s.p = url, 0; s.a = max(0, s.n - (1 << 20)); s.cola = tramo(url, s.a, s.n - 1)
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
    def read(s, n=-1):
        n = s.n - s.p if n is None or n < 0 else min(n, s.n - s.p)
        if n <= 0: return b""
        d = s.cola[s.p - s.a:s.p - s.a + n] if s.p >= s.a else tramo(s.url, s.p, s.p + n - 1); s.p += len(d); return d


def bajar(url, pedir, lado=LADO, hilos=12):
    """pedir: {instante: archivo de salida}. Guarda cada foto con el lado largo a «lado» → cuántas"""
    I = {round(float(os.path.basename(i.filename)[:-4].split("_")[-1]), 3): i for i in zipfile.ZipFile(Lejos(url)).infolist() if i.filename.endswith(".png")}; T = np.array(sorted(I))
    def una(q):
        t, sal = q; j = float(T[int(np.argmin(np.abs(T - t)))])
        if abs(j - t) > 0.02: return 0
        i = I[j]; b = tramo(url, i.header_offset, i.header_offset + 30 + len(i.filename) + 400 + i.compress_size); n, e = struct.unpack("<HH", b[26:30]); c = b[30 + n + e:30 + n + e + i.compress_size]; im = Image.open(io.BytesIO(zlib.decompress(c, -15) if i.compress_type == 8 else c)).convert("RGB"); im.thumbnail((lado, lado), Image.LANCZOS); im.save(sal, quality=95); return 1
    with ThreadPoolExecutor(hilos) as p: return sum(p.map(una, pedir.items()))
