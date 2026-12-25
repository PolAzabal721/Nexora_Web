import os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import papel as pa

PX = 100


def pieza(ny=70, nx=120, s=0):
    r = np.random.default_rng(s); q = np.stack([ndimage.gaussian_filter(r.normal(0, 1, (ny, nx)), 3, mode="wrap") for _ in range(3)], -1); return q / q.std() * 26


def pared(P, W, H, x0, z0=0.0, luz=0.0, r=None):
    h, w = int(H * PX), int(W * PX); yy, xx = np.mgrid[0:h, 0:w]; ny, nx = P.shape[:2]; im = np.array([196., 184., 158.]) + P[(yy + 13) % ny, (xx + x0) % nx]; im[int(h - z0 * PX):] = (120, 128, 118); im = im * (1 + luz * (xx / w - .5))[..., None] + (r or np.random.default_rng(1)).normal(0, 3, im.shape); return np.clip(im, 0, 255).astype(np.uint8)


def test_el_papel_se_saca_entero_y_en_su_sitio():
    P = pieza(); W = {}
    a = pared(P, 4.2, 2.4, 0, .9, .4); l = np.ones(a.shape[:2], bool); l[90:, 60:150] = False; l[:40, 250:300] = False; W["n"] = (a, l, PX)            # con un armario delante
    b = pared(P, 1.4, 2.4, 47, .9); W["e"] = (b, np.ones(b.shape[:2], bool), PX)
    c = pared(P, 3.6, 2.4, 20, .9); c[:, :200] = (170, 178, 160); W["s"] = (c, np.ones(c.shape[:2], bool), PX)                                       # solo a la derecha
    d = np.full((240, 300, 3), 205, np.uint8); W["o"] = (d, np.ones(d.shape[:2], bool), PX)
    no = lambda L: np.array([.95 if z.astype(float).std((0, 1)).mean() > 18 else .02 for z in L]); r = pa.buscar(W, no); assert r, r
    assert abs(r["ancho"] - 1.2) < .03 and abs(r["alto"] - .7) < .03, (r["ancho"], r["alto"]); Q = r["paredes"]; assert set(Q) == {"n", "e", "s"}, Q
    assert all(abs(q["z0"] - .9) < .13 for q in Q.values()), {n: q["z0"] for n, q in Q.items()}; assert 1.8 < Q["s"]["u0"] < 2.25 and Q["s"]["u1"] > 3.5 and Q["n"]["u0"] < .1 and Q["n"]["u1"] > 4.1, Q
    f = lambda n: Q[n]["x0"] % r["ancho"]; g = lambda u, v: min((u - v) % 1.2, (v - u) % 1.2); assert g(f("n") - f("e"), .47) < .05 and g(f("n") - f("s"), .20) < .06, (f("n"), f("e"), f("s"))      # cada pared, con el dibujo corrido lo que toca


def test_sin_papel_no_hace_nada():
    d = np.full((240, 300, 3), 205, np.uint8) + np.random.default_rng(0).integers(0, 6, (240, 300, 3)).astype(np.uint8); assert pa.buscar({"n": (d, np.ones(d.shape[:2], bool), PX)}, lambda L: np.full(len(L), .02)) is None


def test_un_pajaro_del_papel_no_es_un_cuadro():
    P = pieza(); a = pared(P, 4.2, 2.4, 0, .9); a[70:120, 300:350] = (30, 60, 90); l = np.ones(a.shape[:2], bool); r = pa.buscar({"n": (a, l, PX)}, lambda L: np.full(len(L), .95)); assert r and "n" in r["paredes"]
    assert pa.es_del_papel(r, "n", 1.0, 1.5, 1.3, 1.8) > .6 and pa.es_del_papel(r, "n", 3.0, 3.5, 1.2, 1.7) < .2
