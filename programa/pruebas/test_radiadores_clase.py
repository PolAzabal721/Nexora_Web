"""(25 dic) La clase del radiador por las rayas de su frente, y el mueble que es el propio radiador."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy import ndimage
import radiadores as ra

PX = 400


def frente(paso=None, hondo=0.12, fino=False, ruido=2.0, an=1.0):
    h, w = 240, int(an * PX); x = np.arange(w) / PX; r = np.random.default_rng(3); s = np.ones(w)
    if paso: f = (x % paso) / paso; s = 1 - hondo * ((np.abs(f - 0.5) < 0.004 / paso) if fino else (f < 0.4))
    s = ndimage.gaussian_filter1d(s.astype(float), 1.4); I = 210 * s[None, :, None] * (0.85 + 0.15 * x[None, :, None] / an) * np.ones((h, w, 3)); return np.clip(I + r.normal(0, ruido, I.shape), 0, 255).astype(np.uint8), np.ones((h, w), bool)


def test_liso_de_panel_y_de_aluminio():
    assert ra.clase_por_rayas("panel", ra.rayas(*frente(), PX)) == ("liso", None)
    for p in (0.033, 0.048, 0.055):
        k, q = ra.clase_por_rayas("panel", ra.rayas(*frente(p), PX)); assert k == "panel" and abs(q - p) < 0.003, (p, k, q)
    k, q = ra.clase_por_rayas("panel", ra.rayas(*frente(0.080, 0.8, fino=True), PX)); assert k == "aluminio" and abs(q - 0.08) < 0.003


def test_el_toallero_y_lo_que_no_se_ve_se_quedan():
    assert ra.clase_por_rayas("toallero", (30.0, 0.08, 0.9)) == ("toallero", None); im, v = frente(0.048); v[:, 60:] = False; assert ra.rayas(im, v, PX) is None and ra.clase_por_rayas("panel", None) == ("panel", None)


class T:
    def log(s, m): pass


def sala(con_mueble):
    r = np.random.default_rng(0); n = 3000; P = [np.c_[r.uniform(-.7, .7, n), np.full(n, -0.13) + r.normal(0, .008, n), r.uniform(.08, .74, n)]]      # el frente de verdad del acumulador, a 13 cm del centro del radiador
    if con_mueble: P.append(np.c_[r.uniform(-.45, .45, n), np.full(n, -0.36) + r.normal(0, .008, n), r.uniform(.08, .74, n)])
    return np.concatenate(P)


def objetos(): return [dict(id=1, tipo="radiador", nombre="radiador", caja=dict(cx=0, cy=0, sx=1.4, sy=.11, yaw=0, z0=.06, z1=.78)), dict(id=2, tipo="mueble_bajo", nombre="mueble bajo", caja=dict(cx=0, cy=-.15, sx=.9, sy=.42, yaw=0, z0=.06, z1=.76))]


def test_el_mueble_que_es_el_radiador():
    O = objetos(); assert ra.repetidos(T(), O, sala(False)) == 1 and len(O) == 1 and 0.16 < O[0]["hondo"] < 0.22
    O = objetos(); assert ra.repetidos(T(), O, sala(True)) == 0 and len(O) == 2


def test_lo_hondo_se_mide_desde_la_pared():
    O = objetos(); O[0]["caja"]["cy"] = -0.06; W = [dict(a=[2.0, 0.06], b=[-2.0, 0.06])]      # la caja del radiador, seis centímetros separada de donde está; la pared, a 6 cm del origen, con la sala hacia -y
    W = W if ra._a_la_pared(np.array([0.0, -0.06]), np.array([1.0, 0.0]), W[0]) is not None else [dict(a=[-2.0, 0.06], b=[2.0, 0.06])]
    assert ra.repetidos(T(), O, sala(False), W) == 1 and 0.16 < O[0]["hondo"] < 0.22, O
