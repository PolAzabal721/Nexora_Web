"""(25 dic) El azulejo de una pared: se encuentra su pieza, su colocación (recta o a rompejuntas) y hasta dónde llega; una reja, unas persianas y una pared pintada no son azulejo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import alicatado as al

R = np.random.default_rng(0); PX = 160


def pared(L, H, an, alt, sh, z1, px=PX, fu=0.03, fz=0.02, dibujo=True):
    """crema con juntas grises y una flor en cada pieza hasta z1 metros del suelo; por encima, pintura"""
    h, w = int(H * px), int(L * px); y, x = np.mgrid[0:h, 0:w] / px; z = H - y; j = np.floor((z - fz) / alt); u = ((x - fu) / an + (sh * (j % 2))) % 1; v = ((z - fz) / alt) % 1
    im = np.full((h, w, 3), (205., 190, 160)); im[(np.minimum(u, 1 - u) * an < .003) | (np.minimum(v, 1 - v) * alt < .003)] = (120, 112, 100)
    if dibujo: im[(np.hypot((u - .45) * an, (v - .55) * alt) < .025) | (np.hypot((u - .6) * an, (v - .4) * alt) < .012)] = (150, 90, 60)
    im[z > z1] = (230, 200, 90); im *= (0.75 + 0.35 * x / L)[..., None]; return np.clip(im + R.normal(0, 2.5, im.shape), 0, 255).astype(np.uint8)


def test_recto_y_a_rompejuntas():
    a, b = pared(2.4, 2.5, .15, .15, .5, 1.9), pared(1.6, 2.5, .15, .15, 0.0, 1.9); m1, m2 = np.ones(a.shape[:2], bool), np.ones(b.shape[:2], bool); m1[int(1.4 * PX):, int(.9 * PX):int(1.5 * PX)] = False; a[int(.8 * PX):int(1.2 * PX), int(.3 * PX):int(.6 * PX)] = (20, 20, 25)      # un hueco sin ver y algo colgado
    r = al.encontrar(dict(n=(a, m1), e=(b, m2)), PX); assert r and abs(r["ancho"] - .15) < .004 and abs(r["alto"] - .15) < .004 and set(r["paredes"]) == {"n", "e"}
    n, e = r["paredes"]["n"], r["paredes"]["e"]; assert n["sh"] == .5 and e["sh"] == 0 and all(abs(q["z1"] - 1.9) < .09 for q in (n, e)) and n["u0"] == 0 and abs(n["u1"] - 2.4) < .02 and r["lisa"] > .02


def test_lo_que_se_repite_y_no_es_azulejo():
    h, w = int(2.5 * PX), int(2.4 * PX); y, x = np.mgrid[0:h, 0:w] / PX; ru = lambda im: np.clip(im[..., None] * np.ones(3) + R.normal(0, 3, (h, w, 3)), 0, 255).astype(np.uint8); m = np.ones((h, w), bool)
    assert al.encontrar(dict(n=(ru(np.where((x / .12) % 1 < .15, 40., 200.)), m)), PX) is None and al.encontrar(dict(n=(ru(np.where((y / .05) % 1 < .3, 90., 200.)), m)), PX) is None and al.encontrar(dict(n=(ru(np.full((h, w), 190.)), m)), PX) is None      # una reja, una persiana, pintura


def test_se_corta_donde_empieza_otra_cosa():
    a = pared(3.0, 2.5, .2, .25, 0.0, 1.5, dibujo=False); a[:, :int(1.1 * PX)] = np.clip(np.full((a.shape[0], int(1.1 * PX), 3), (90, 60, 40)) + R.normal(0, 4, (a.shape[0], int(1.1 * PX), 3)), 0, 255).astype(np.uint8)
    r = al.encontrar(dict(n=(a, np.ones(a.shape[:2], bool))), PX); q = r["paredes"]["n"]; assert abs(q["u0"] - 1.1) < .22 and abs(q["u1"] - 3.0) < .01 and abs(q["z1"] - 1.5) < .13
