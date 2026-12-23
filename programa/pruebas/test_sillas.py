import os, sys, types, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_objetos as eo
T = types.SimpleNamespace(log=lambda m: None); R = np.random.default_rng(0)
def trozo(x0, x1, y0, y1, z0, z1, n=900): return np.c_[R.uniform(x0, x1, n), R.uniform(y0, y1, n), R.uniform(z0, z1, n)]
def monta(*L):
    X = np.concatenate(L); o = []; k = 0
    for i, q in enumerate(L): idx = list(range(k, k + len(q))); k += len(q); o.append(dict(id=i, tipo="silla", nombre=f"silla {i}", idx=idx, caja=eo.obb_xy(q), detecciones=9 - i))
    return X, o, np.arange(len(X))


def test_respaldo_y_asiento_son_una_silla():
    X, o, s = monta(trozo(0, .45, 0, .4, .05, .5), trozo(0, .45, .42, .52, .5, .95)); r = eo.sillas_dobles(T, o, X, [], s); assert len(r) == 1 and r[0]["caja"]["z1"] > 0.85


def test_dos_sillas_juntas_siguen_siendo_dos():
    X, o, s = monta(trozo(0, .45, 0, .5, .05, .95), trozo(.55, 1.0, 0, .5, .05, .95)); assert len(eo.sillas_dobles(T, o, X, [], s)) == 2


def test_teclado_sobre_la_mesa_no_es_silla():
    X, o, s = monta(trozo(0, .45, 0, .5, .05, .95), trozo(.6, 1.1, -.3, 0, .73, .81)); r = eo.sillas_dobles(T, o, X, [], s); assert len(r) == 1 and r[0]["id"] == 0
