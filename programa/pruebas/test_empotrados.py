"""(31 dic, Pol) armarios metidos en la pared, con un hueco en medio donde van la tabla y el espejo"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import empotrados as em


class T:
    def log(s, m): pass


def _nube(plano=True):
    r = np.random.RandomState(0); n = 60000; u, z = r.uniform(0, 2.6, n), r.uniform(0, 2.5, n); d = np.full(n, 0.56 if plano else 0.0); h = (u > 0.9) & (u < 1.75) & (z < 1.9); d[h] = 0.0
    if not plano: d[(u < 0.8) & (z < 2.0)] = 0.56
    X = np.c_[2.41 - d + r.normal(0, 0.004, n), 0.94 - u, z]; k = 3000; tb = np.c_[2.41 - r.uniform(0.02, 0.54, k), 0.94 - r.uniform(0.92, 1.73, k), 0.72 + r.normal(0, 0.003, k)]; return np.concatenate([X, tb])


def _esc():
    A = lambda i, cy, sx, z0, z1, np_: dict(id=i, nombre=f"a{i}", tipo="armario", frente="y0", texturas={}, color=[150, 80, 30], paneles=[dict(u0=k / np_, u1=(k + 1) / np_, v0=0.0, v1=1.0, tipo="puerta", bisagra="i", tiradores=[[0.9, 0.5, False, 0.03]]) for k in range(np_)], caja=dict(cx=2.12, cy=cy, sx=sx, sy=0.58, yaw=-1.5708, z0=z0, z1=z1))
    return dict(medidas=dict(alto=2.5), paredes=[dict(nombre="e", a=[2.41, 0.94], b=[2.41, -1.66], cuadros=[dict(u0=1.0, u1=1.6, z0=0.85, z1=1.5, espejo=True)])],
                objetos=[A(1, 0.51, 0.8, 0.1, 1.67, 2), A(2, -0.13, 1.3, 1.92, 2.4, 3), A(3, -1.24, 0.8, 0.0, 2.45, 2), dict(id=4, nombre="mesa 2", tipo="mesa", color=[230, 230, 228], caja=dict(cx=2.09, cy=-0.37, sx=0.78, sy=0.6, yaw=-1.57, z0=0.6, z1=1.0))])


def test_frente_hueco_tabla_y_espejo():
    e = _esc(); assert em.poner(T(), e, _nube()) == 1; r = e["empotrados"][0]; h = r["huecos"][0]
    assert abs(r["fondo"] - 0.56) < 0.03 and abs(h[0] - 0.9) < 0.07 and abs(h[1] - 1.75) < 0.07 and h[2] == 0.0 and abs(h[3] - 1.9) < 0.12
    assert not any(o["nombre"] == "mesa 2" for o in e["objetos"]) and abs(r["tablas"][0]["z"] - 0.72) < 0.03 and abs(e["paredes"][0]["cuadros"][0]["z0"] - 0.72) < 0.03
    o = next(o for o in e["objetos"] if o["id"] == 2); assert len(o["paneles"]) == 4 and o["caja"]["sx"] > 1.6 and abs(sum(p["u1"] - p["u0"] for p in o["paneles"]) - 1) < 0.01


def test_un_armario_suelto_no_es_un_frente():
    e = _esc(); assert em.poner(T(), e, _nube(plano=False)) == 0 and len(e["objetos"]) == 4


def test_el_marco_blanco_aunque_se_cuele_la_madera():
    c = np.r_[np.tile([150, 146, 140], (300, 1)), np.tile([154, 90, 40], (900, 1))]; v = em.tono_del_marco(c); assert min(v) > 190
