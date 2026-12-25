# (25 dic) Las juntas del suelo a cualquier ángulo, y la tarima por sus tablas
import math, os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import suelos

PX = 360


def suelo(que, paso, grados, an=3.4, al=2.8, junta=34, ruido=5, semilla=0, corrida=0.0):
    r = np.random.default_rng(semilla); h, w = int(al * PX), int(an * PX); y, x = np.mgrid[:h, :w] / PX; y = -y; a = math.radians(grados); u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a); im = np.zeros((h, w, 3), np.float32) + (150, 88, 58); d = lambda t: np.abs((t / paso + 0.5) % 1 - 0.5) * paso
    m = d(v) < 0.003
    if que == "baldosa": m = m | (d(u) < 0.003)
    im[m] += junta; im += r.normal(0, ruido, (h, w, 1)); im *= (0.8 + 0.4 * ndimage.gaussian_filter(r.normal(0, 1, (h // 8, w // 8)), 12).repeat(8, 0).repeat(8, 1)[:h, :w, None] * 12) if False else 1.0; im = ndimage.gaussian_filter(im, (0.8, 0.8, 0)); return np.clip(im, 0, 255).astype(np.uint8), np.ones((h, w), bool)


def test_baldosa_recta_y_a_rombo():
    for paso, grados in ((0.33, 0), (0.165, 45), (0.20, 20)):
        im, li = suelo("baldosa", paso, grados); r = suelos.juntas_suelo(im, li, PX); q = r["rejilla"]; assert q, (paso, grados, r); assert abs(q["ancho"] - paso) < 0.006 and abs(q["alto"] - paso) < 0.006, q; assert min(abs((q["giro"] - grados + k) % 90) for k in (0, 90)) < 3 or abs((q["giro"] - grados) % 90 - 90) < 3, (grados, q); assert np.abs(np.array(q["color"]) - (150, 88, 58)).max() < 8 and sum(q["junta"]) > sum(q["color"]) + 20, q


def test_tarima_son_tablas_y_no_baldosa():
    im, li = suelo("tarima", 0.12, 0, junta=-34); r = suelos.juntas_suelo(im, li, PX); assert r["rejilla"] is None and r["tablas"], r; assert abs(r["tablas"]["ancho"] - 0.12) < 0.006 and r["tablas"]["giro"] in (0.0, 180.0), r
    im, li = suelo("tarima", 0.12, 90, junta=-34); assert suelos.juntas_suelo(im, li, PX)["tablas"]["giro"] == 90.0


def test_una_moqueta_no_tiene_juntas():
    r = np.random.default_rng(3); im = np.clip(np.float32([176, 150, 128]) + 9 * ndimage.gaussian_filter(r.normal(0, 1, (900, 1100, 1)), (1.2, 1.2, 0)) * 3, 0, 255).astype(np.uint8); q = suelos.juntas_suelo(im, np.ones(im.shape[:2], bool), PX); assert q["rejilla"] is None and q["tablas"] is None and q["ventanas"] > 4, q


def test_el_color_sale_de_donde_se_ven_las_juntas():
    im, li = suelo("tarima", 0.125, 0, an=4.4, junta=-34); im = im.copy(); im[:, :int(1.9 * PX)] = (236, 234, 230); q = suelos.juntas_suelo(im, li, PX)["tablas"]; assert q and sum(q["color"]) < 380, q      # el plato de ducha blanco de al lado no es la tarima


def test_la_baldosa_se_pinta_con_su_junta():
    A, an, al = suelos.pintar_baldosa(0.167, 0.167, [146, 81, 54], [200, 180, 160], grueso=0.006, varia=0.05); assert an >= 1.3 and A.shape[1] > 500; assert A[0, :, 1].mean() > 150 and A[int(0.08 * 420), int(0.08 * 420), 1] < 110


def test_las_fotos_votan_donde_esta_la_alfombra():
    import alfombras_vistas as av
    from test_menudo import camara, W, H
    B = dict(x0=0.0, x1=4.0, y0=0.0, y1=3.0); S, cams = [], []; g_ = math.radians(20)
    for i in range(6):
        c = camara((0.6 + 0.5 * i, -0.6, 1.6), (2.0, 1.5, 0.0), i); yy, xx = np.mgrid[:H, :W]; d = np.stack([(xx + .5 - c.cx) / c.fx, (yy + .5 - c.cy) / c.fy, np.ones(xx.shape)], -1) @ np.asarray(c.R); t = -c.C[2] / np.where(d[..., 2] > -1e-6, -1e-6, d[..., 2]); P = c.C + d * t[..., None]; u, v = (P[..., 0] - 2) * math.cos(g_) + (P[..., 1] - 1.5) * math.sin(g_), -(P[..., 0] - 2) * math.sin(g_) + (P[..., 1] - 1.5) * math.cos(g_); M = (np.abs(u) < 0.85) & (np.abs(v) < 0.55) & (d[..., 2] < 0); c.profundidad = lambda D=np.where(d[..., 2] < 0, t, 0).astype(np.float32): D; cams.append(c); S.append((i, M))
    P, N = av.votar(cams, B, S); F = av.figuras(P, N, B, 12.0); assert len(F) == 1, F; q = F[0]; assert abs(q["cx"] - 2) < 0.05 and abs(q["cy"] - 1.5) < 0.05 and abs(q["an"] - 1.7) < 0.12 and abs(q["al"] - 1.1) < 0.12 and abs(q["giro"] - 20) < 4 and not q["redonda"], q


def test_rayas_de_la_moqueta_no_son_tablas():
    """45662884: rayas de 10 cm a 99°, flojas, en una moqueta clara; y las de verdad de 41159465 y 44358693"""
    import suelos
    assert not suelos.tablas_creibles(dict(ancho=0.10, giro=99.0, fuerza=0.10), dict(moqueta=0.45, tarima=0.20, vinilo=0.13, baldosa=0.11))
    assert suelos.tablas_creibles(dict(ancho=0.085, giro=3.0, fuerza=0.148), dict(tarima=0.96, espiga=0.03)) and suelos.tablas_creibles(dict(ancho=0.078, giro=0.0, fuerza=0.145), dict(moqueta=0.6, tarima=0.2))
    assert suelos.tablas_creibles(dict(ancho=0.12, giro=90.0, fuerza=0.09), dict(tarima=0.7, moqueta=0.1))
