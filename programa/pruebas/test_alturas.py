import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import alturas as al


def nube(cajas, dens=900, ruido=0.004, semilla=0):
    """caras de delante, de arriba y de los lados de unas cajas (cx, cy, sx, sy, z0, z1) → puntos y normales"""
    r = np.random.default_rng(semilla); P, N = [], []
    for cx, cy, sx, sy, z0, z1 in cajas:
        for a, b, f, n in ((sx, z1 - z0, lambda u, v: (cx + u, cy - sy / 2 + 0 * u, (z0 + z1) / 2 + v), (0, -1, 0)), (sy, z1 - z0, lambda u, v: (cx + sx / 2 + 0 * u, cy + u, (z0 + z1) / 2 + v), (1, 0, 0)), (sx, sy, lambda u, v: (cx + u, cy + v, z1 + 0 * u), (0, 0, 1))):
            k = int(a * b * dens); u, v = r.uniform(-a / 2, a / 2, k), r.uniform(-b / 2, b / 2, k); P.append(np.stack(f(u, v), 1)); N.append(np.tile(np.array(n, float), (k, 1)))
    P = np.concatenate(P); return P + r.normal(0, ruido, P.shape), np.concatenate(N)


def test_la_tostadora_no_hace_mas_alto_el_mueble():
    X, N = nube([(0, 0, 1.4, 0.6, 0.0, 0.92), (0.3, 0.05, 0.3, 0.2, 0.92, 1.13)]); o = dict(tipo="armario", caja=dict(cx=0, cy=0, sx=1.4, sy=0.6, yaw=0.0, z0=0.0, z1=1.14)); a, z, s = al.medir(o, X, N); assert a == 0.0 and abs(z - 0.92) < 0.03


def test_un_mueble_de_cocina_colgado_empieza_donde_empieza():
    X, N = nube([(0, 0, 0.8, 0.35, 1.40, 2.15), (0, 0.17, 0.8, 0.02, 0.92, 1.40)]); o = dict(tipo="armario", caja=dict(cx=0, cy=0, sx=0.8, sy=0.35, yaw=0.0, z0=1.18, z1=2.15)); a, z, s = al.medir(o, X, N); assert abs(a - 1.40) < 0.05 and abs(z - 2.15) < 0.04


def test_sin_puntos_se_queda_como_estaba():
    X, N = nube([(5, 5, 1, 1, 0, 1)]); o = dict(tipo="armario", caja=dict(cx=0, cy=0, sx=0.8, sy=0.35, yaw=0.0, z0=0.0, z1=1.9)); assert al.medir(o, X, N) == (0.0, 1.9, 0.0)


class T:
    def __init__(s): s.L = []
    def log(s, x): s.L.append(x)


def test_corregir_apunta_y_no_toca_otras_cosas():
    X, N = nube([(0, 0, 1.4, 0.6, 0.0, 0.92), (0.3, 0.05, 0.3, 0.2, 0.92, 1.13)]); L = [dict(tipo="armario", nombre="a", caja=dict(cx=0, cy=0, sx=1.4, sy=0.6, yaw=0.0, z0=0.0, z1=1.14)), dict(tipo="sofa", nombre="s", caja=dict(cx=0, cy=0, sx=1.4, sy=0.6, yaw=0.0, z0=0.0, z1=1.14))]; t = T(); assert al.corregir(t, L, X, N) == 1 and L[1]["caja"]["z1"] == 1.14 and "a: 0.00–1.14 → 0.00–0.9" in t.L[0]
