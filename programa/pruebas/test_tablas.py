"""El suelo de tablas: se mide el ancho por las juntas, no se inventa si no se ven, y lo que se pinta casa por los cuatro lados."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tablas


def suelo(w, px=300, m=3.0, ruido=3.0, semilla=0):
    r = np.random.default_rng(semilla); n = int(m * px); a = np.full((n, n), 150.0); y = 0.07
    while y < m: a[int(y * px):int((y + w) * px)] *= np.exp(r.normal(0, .05)); a[int(y * px):int(y * px) + 1] *= .7; y += w
    a = a + np.repeat(r.normal(0, ruido, (n, n // 20 + 1)), 20, 1)[:, :n]; return np.repeat(np.clip(a, 0, 255).astype(np.uint8)[..., None], 3, 2)


def test_mide_el_ancho_de_las_tablas():
    for w in (.09, .14, .22):
        im = suelo(w); q = tablas.medir(im, np.ones(im.shape[:2], bool), 300, 0.0); assert q and abs(q["ancho"] - w) < .02 * w + .002, (w, q)
    im = np.rot90(suelo(.14)); q = tablas.medir(im, np.ones(im.shape[:2], bool), 300, 90.0); assert q and abs(q["ancho"] - .14) < .005


def test_sin_juntas_no_se_inventa():
    im = np.clip(150 + np.random.default_rng(3).normal(0, 5, (900, 900, 3)), 0, 255).astype(np.uint8); assert tablas.medir(im, np.ones(im.shape[:2], bool), 300, 0.0) is None


def test_lo_pintado_casa_y_tiene_su_ancho(tmp_path):
    f = str(tmp_path / "chapa.jpg"); r = np.random.default_rng(1); Image.fromarray(np.clip(170 + np.repeat(r.normal(0, 4, (400, 1, 3)), 400, 1), 0, 255).astype(np.uint8)).save(f)
    A, N, m = tablas.pintar(.2, .05, dict(color=f, m=1.0, veta="h"), lado=2.4, px=300); assert A.shape[0] == A.shape[1] == N.shape[0] and abs(m / .2 - round(m / .2)) < 1e-6 and A.min() > 20      # ni un hueco sin pintar
    d = lambda x, y: np.abs(x.astype(float) - y).mean(); assert d(A[:, 0], A[:, -1]) < 14 and abs(N[..., 2].mean() - 255) < 12
    q = tablas.medir(np.tile(A, (2, 1, 1)), np.ones((2 * A.shape[0], A.shape[1]), bool), A.shape[0] / m, 0.0); assert q and abs(q["ancho"] - .2) < .006
