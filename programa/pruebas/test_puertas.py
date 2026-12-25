"""(25 dic) Los cristales y los plafones de una puerta, los que son y donde están; y el hueco de la puerta abierta no es una puerta de cristal."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import puertas

PX, W, H = 220, .74, 1.98


def hoja(color=(196, 150, 104), ruido=2.0):
    r = np.random.default_rng(0); h, w = int(H * PX), int(W * PX); im = np.tile(np.array(color, float), (h, w, 1)); im *= np.linspace(1.12, .78, h)[:, None, None]; return im + r.normal(0, ruido, (h, w, 1)), np.ones((h, w), bool)


def caja(im, u0, u1, z0, z1, c): h = im.shape[0]; im[int(h - z1 * PX):int(h - z0 * PX), int(u0 * PX):int(u1 * PX)] = c


def raya(im, u0, u1, z, f): h = im.shape[0]; y = int(h - z * PX); im[y - 2:y + 2, int(u0 * PX):int(u1 * PX)] *= f


def igual(a, b, tol=.03): return len(a) == len(b) and all(abs(x - y) < tol for p, q in zip(sorted(a), sorted(b)) for x, y in zip(p, q))


def test_seis_cristales():
    im, v = hoja(); C = [[a, b, c, d] for c, d in ((.62, .98), (1.02, 1.38), (1.42, 1.84)) for a, b in ((.10, .345), (.395, .64))]
    for q in C: caja(im, *q, (120, 132, 110))
    P = puertas.cristales(im.clip(0, 255).astype(np.uint8), v, PX); assert igual(P, C), P


def test_la_fila_rota_copia_a_las_demas():
    im, v = hoja((225, 215, 200)); C = [[.14, .60, z, z + .32] for z in (.2, .6, 1.0, 1.4)]
    for q in C: caja(im, *q, (105, 92, 80))
    caja(im, .40, .48, 1.4, 1.72, im[60, 10]); P = puertas.cristales(im.clip(0, 255).astype(np.uint8), v, PX); assert igual(P, C), P


def test_dos_cristales_con_el_liston_a_la_sombra():
    im, v = hoja((170, 158, 146)); caja(im, .09, .65, 1.05, 1.88, (205, 212, 206)); caja(im, .34, .41, 1.05, 1.88, (110, 100, 92)); P = puertas.cristales(im.clip(0, 255).astype(np.uint8), v, PX); assert len(P) == 2 and abs(P[0][1] - .34) < .03 and abs(P[1][0] - .41) < .03, P


def test_seis_plafones_y_una_lisa():
    im, v = hoja((228, 214, 190), 1.0); F = ((.23, .68), (.90, 1.38), (1.50, 1.80))
    for z0, z1 in F:
        for a, b in ((.09, .33), (.41, .65)): raya(im, a, b, z0, 1.08); raya(im, a, b, z1, .88)
    P = puertas.plafones(im.clip(0, 255).astype(np.uint8), v, PX); assert len(P) == 6 and all(min(abs(q[2] - a) + abs(q[3] - b) for a, b in F) < .06 for q in P), P
    im, v = hoja((228, 214, 190), 1.0); assert puertas.plafones(im.clip(0, 255).astype(np.uint8), v, PX) == []


def test_un_plafon_de_lado_a_lado():
    im, v = hoja((228, 214, 190), 1.0); raya(im, .10, .64, .2, 1.1); raya(im, .10, .64, .5, .85); P = puertas.plafones(im.clip(0, 255).astype(np.uint8), v, PX, .58); assert len(P) == 1 and P[0][1] - P[0][0] > .4, P


def test_los_cantos_de_la_hoja():
    """el recuadro la dejaba en 68 cm y con lo alto en el marco"""
    r = np.random.default_rng(0); m, w_, h_ = .2, .68, 1.98; im = np.full((int((h_ + m) * PX), int((w_ + 2 * m) * PX), 3), 190.0); h = im.shape[0]; x = lambda u: int((u + m) * PX); im[int(h - 2.02 * PX):, x(-.09):x(.82)] = 215; im[int(h - 1.94 * PX):, x(-.02):x(.75)] = (178, 120, 74); im = np.clip(im + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8)
    d = puertas.cantos(im, np.ones(im.shape[:2], bool), PX, m, w_, h_); assert abs(d[0] + .02) < .012 and abs(d[1] - .07) < .012 and abs(d[2] + .04) < .012, d
    im = np.full(im.shape, 200, np.uint8); assert puertas.cantos(im, np.ones(im.shape[:2], bool), PX, m, w_, h_) == (0, 0, 0)
