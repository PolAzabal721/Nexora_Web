"""(1 ene) un inodoro se mira por la punta: en cinco baños salía de lado, con la cisterna en el costado largo; y la loza recta tapa un mueble de un metro"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import banos

t = types.SimpleNamespace(log=lambda s: None)
W = [dict(nombre=f"p{i}", a=a, b=b) for i, (a, b) in enumerate([((0, 2), (2, 2)), ((2, 2), (2, 0)), ((2, 0), (0, 0)), ((0, 0), (0, 2))])]


def test_de_lado_no(monkeypatch=None):
    banos._notas = lambda F, Q: {}; banos._fotos = lambda *a, **k: []; banos.hondo_taza = lambda *a: 0
    for fr in ("x0", "x1", "y0"):
        o = dict(id=1, tipo="inodoro", nombre="inodoro", frente=fr, caja=dict(cx=0.19, cy=1.66, sx=0.38, sy=0.68, yaw=0.0, z0=0.0, z1=0.8)); banos.poner(t, dict(objetos=[o], paredes=W, medidas=dict(alto=2.5)), [], lambda *a: [], np.zeros((5, 3))); assert o["frente"] == "y0", (fr, o["frente"])


def test_loza_de_un_metro():
    m = dict(id=2, tipo="mueble_bajo", nombre="m", frente="y0", caja=dict(cx=1.0, cy=1.75, sx=0.98, sy=0.5, yaw=0.0, z0=0.0, z1=0.83))
    for forma, sale in (("recto", True), ("redondo", False)):
        o = dict(id=3, tipo="lavabo", mueble=2, sobre=True, forma_lavabo=forma, caja=dict(cx=1.0, cy=1.75, sx=0.55, sy=0.42, yaw=0.0, z0=0.7, z1=0.87)); q = dict(m, caja=dict(m["caja"])); banos.sobre_su_mueble(t, dict(objetos=[o, q]), o, np.zeros((5, 3))); assert (o["caja"]["sx"] > 0.95) == sale, forma


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
