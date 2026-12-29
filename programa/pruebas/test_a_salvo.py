"""(29 dic) un paso roto no se lleva a los demás"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import a_salvo


class _T:
    def __init__(self): self.L = []
    def log(self, m): self.L.append(m)


@a_salvo.pasos
def _hacer(t, objs, malo):
    """pasos"""
    n = 1
    if malo:
        n = 1 / 0
    for o in objs:
        o["visto"] = n
    objs.append(dict(fin=True))
    return len(objs)


def test_sigue_con_los_demas():
    t = _T(); O = [{}, {}]; assert _hacer(t, O, True) == 3 and O[0]["visto"] == 1 and O[-1]["fin"]; assert len(t.L) == 1 and "ZeroDivisionError" in t.L[0] and "test_a_salvo.py" in t.L[0]
    t = _T(); assert _hacer(t, [{}], False) == 2 and not t.L


def test_las_etapas_siguen_enteras():
    import inspect, etapa_detalle, etapa_escena
    assert list(inspect.signature(etapa_detalle.ejecutar).parameters) == ["t", "esc", "cams", "crudo"] and list(inspect.signature(etapa_escena.ejecutar).parameters) == ["t"]


def test_altos_del_reves():
    import numpy as np, alturas
    r = np.random.default_rng(0); n = 4000; X = np.c_[r.uniform(-.13, .13, n), r.uniform(-.13, .13, n), r.normal(.45, .003, n)]; N = np.tile([0, 0, 1.0], (n, 1)); o = dict(tipo="armario", nombre="a", caja=dict(cx=0.0, cy=0.0, sx=.26, sy=.27, yaw=0.0, z0=.5, z1=.6)); alturas.corregir(_T(), [o], X, N); assert o["caja"]["z1"] - o["caja"]["z0"] > 0.09
