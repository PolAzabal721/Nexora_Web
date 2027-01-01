"""(31 dic) la cama con su forma medida y su foto"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import camas

O = lambda **k: dict(tipo="cama", frente="y0", caja=dict(cx=1.0, cy=2.0, sx=1.4, sy=2.0, yaw=0.0, z0=0.0, z1=0.5), cama=dict(alto_colchon=0.5, **k))


def nube(f, n=60000):
    r = np.random.default_rng(0); x, y = r.uniform(0.3, 1.7, n), r.uniform(1.0, 3.0, n); return np.c_[x, y, 0.5 + f(x, y) + r.normal(0, 0.005, n)]


def test_el_bulto_sale_donde_esta():
    """un edredón amontonado a los pies, a un lado"""
    r = camas.relieve(O(), nube(lambda x, y: 0.2 * np.exp(-((x - 0.7) ** 2 + (y - 1.5) ** 2) / 0.04))); Z = np.array(r["z"]); assert 0.13 < Z.max() < 0.22
    j, i = np.unravel_index(Z.argmax(), Z.shape); q0, p, a, L, A = camas.ejes(O()); P = q0 + a * ((i + 0.5) / r["nx"] * 2 * A - A) - p * ((j + 0.5) / r["ny"] * 2 * L - L); assert np.hypot(P[0] - 0.7, P[1] - 1.5) < 0.12


def test_sin_verla_no_se_inventa():
    X = nube(lambda x, y: 0 * x); assert camas.relieve(O(), X[X[:, 1] < 1.8]) is None


def test_la_almohada_no_cuenta():
    """la almohada va aparte: donde está, la colcha se queda como lo de al lado"""
    X = nube(lambda x, y: np.where((y > 2.6) & (np.abs(x - 1) < 0.3), 0.18, 0.0)); assert np.array(camas.relieve(O(almohadas=[dict(u=-0.8, v=0.0, w=0.62)]), X)["z"]).max() < 0.05


def test_la_sombra_blanca_no_amarillea_y_la_manta_sigue_oscura():
    im = np.full((100, 100, 3), (200, 185, 150), np.float32); im[50:60] = (110, 92, 55); im[80:, 60:] = (40, 44, 52); r = camas.a_su_luz(im, [240, 238, 234], True).astype(float)
    assert r[70, 20].min() > 185 and np.ptp(r[55, 20]) < 20 and r[55, 20].mean() < r[70, 20].mean() - 20 and r[90, 80].mean() < 100 and r.max() <= 250


def test_dibujo_y_arrugas():
    px = 220; y, x = np.mgrid[:300, :300]; r = np.random.default_rng(1); from scipy import ndimage
    rayas = np.where((x // 7) % 2 == 0, 210.0, 90.0); n = ndimage.gaussian_filter(r.normal(0, 1, (300, 300)), 3); arr = 180 * np.exp(0.10 * n / n.std()); f = lambda a: np.repeat(a[..., None], 3, 2).astype(np.float32)
    assert camas.estampado(f(rayas), px) and not camas.estampado(f(arr), px) and np.abs(camas.pliegues(f(rayas), px)).max() < 0.002 < np.abs(camas.pliegues(f(arr), px)).max() <= 0.009


def test_la_foto_no_coge_lo_de_mas_alla():
    """donde la nube no tiene cama se rellena con la tela de al lado"""
    im = np.full((80, 60, 3), 200, np.float32); im[:, 50:] = (160, 60, 10); r = dict(paso=0.05, hay=["1" * 10 + "0" * 2] * 16); q = camas._sin_lo_de_fuera(im, r, (0, 1, 0, 1)); assert np.abs(q[:, 58] - 200).max() < 30
