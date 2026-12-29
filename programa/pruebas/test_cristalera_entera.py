"""(29 dic) una cristalera a trozos es una sola"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _w(): return dict(nombre="p", vanos=[dict(u0=0.9, u1=2.25, z1=2.37)]), [dict(u0=1.99, u1=2.6, z0=0.48, z1=2.13)], [dict(u0=0.3, u1=1.05, z0=0.0, z1=2.1), dict(u0=3.5, u1=4.3, z0=0.0, z1=2.1)]


def test_se_unen():
    import cristaleras as k
    w, v, p = _w(); V, P = k.unir(w, v, p, lambda q: dict(cristalera=0.7, paso=0.1, puerta=0.2), lambda m: None); assert len(V) == 1 and (V[0]["u0"], V[0]["u1"], V[0]["z0"]) == (0.3, 2.6, 0.0) and P == [p[1]] and w["vanos"] == []


def test_puertas_dobles_no():
    import cristaleras as k
    w, v, p = _w(); V, P = k.unir(w, v, p, lambda q: dict(cristalera=0.1, paso=0.4, puerta=0.5), lambda m: None); assert V == v and P == p and len(w["vanos"]) == 1


def test_una_ventana_y_una_puerta_estrechas_no_se_preguntan():
    import cristaleras as k
    w = dict(nombre="p", vanos=[]); v, p = [dict(u0=0.0, u1=0.5, z0=0.0, z1=2.1)], [dict(u0=0.6, u1=1.3, z0=0.0, z1=2.1)]; assert k.unir(w, v, p, None, None) == (v, p)
