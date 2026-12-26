import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import math
import numpy as np
import cocina


class T:
    def __init__(self): self.L = []
    def log(self, *a): self.L.append(" ".join(str(x) for x in a))


def test_el_color_de_lo_negro_pulido_es_lo_que_menos_refleja():
    r = np.random.default_rng(0); base = r.normal([26, 27, 26], 3, (6000, 3)); madera = r.normal([150, 96, 52], 12, (9000, 3)) * r.uniform(0.3, 0.8, (9000, 1)) + 20
    c = cocina.color_de_negra([np.clip(base, 0, 255), np.clip(madera, 0, 255)]); assert max(c) < 48 and max(c) - min(c) < 8, c
    assert cocina.color_de_negra([]) == [30, 29, 30]


def test_la_caja_de_la_encimera_queda_del_lado_de_dentro():
    w = dict(nombre="p", a=[0, 0], b=[4, 0]); b = cocina.caja_de_encimera(dict(pared="p", u0=1.0, u1=3.0, prof=0.6, z=0.9), w)
    assert abs(b["cx"] - 2.0) < 1e-6 and abs(b["cy"] + 0.3) < 1e-6 and b["sx"] == 2.0 and b["sy"] == 0.6 and abs(b["yaw"]) < 1e-6


def _isla(monkeypatch, negra, notas):
    monkeypatch.setattr(cocina, "tono_de_tapa", lambda cams, X, B, n=4: notas)
    r = np.random.default_rng(1); X = np.c_[r.uniform(-0.9, 0.9, 4000), r.uniform(-0.4, 0.4, 4000), np.full(4000, 0.905)]; N = np.tile([0, 0, 1.0], (4000, 1))
    o = dict(id=1, nombre="isla", tipo="mueble_bajo", color=[120, 70, 30], caja=dict(cx=0.0, cy=0.0, sx=2.0, sy=1.0, yaw=0.0, z0=0.0, z1=0.95)); e = dict(pared="p", u0=0, u1=2, prof=0.6, z=0.90, color=[32, 31, 31], que="piedra", **(dict(negra=True) if negra else {}))
    cocina.islas(T(), dict(encimeras=[e], objetos=[o]), None, X, N, lambda cams, o: [140, 112, 84]); return o.get("isla")


def test_la_isla_de_granito_negro_que_refleja_la_madera(monkeypatch):
    n = dict(negra=0.8, gris=0.05, blanca=0.0, beige=0.05, madera=0.1, color=0.0); q = _isla(monkeypatch, True, n)
    assert q and q["negra"] and q["color"] == [32, 31, 31]
    assert _isla(monkeypatch, True, dict(n, negra=0.1, madera=0.8)) is None and _isla(monkeypatch, False, n) is None
