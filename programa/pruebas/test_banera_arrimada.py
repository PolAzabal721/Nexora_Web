"""(1 ene) la bañera de obra llega a sus paredes; la exenta no las atraviesa"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import banos


def cuarto(an, al):
    P = [(0, 0), (an, 0), (an, al), (0, al)]; W = [dict(nombre=f"p{i}", a=list(P[i]), b=list(P[(i + 1) % 4])) for i in range(4)]
    import numpy as np
    a = np.array(W[0]["a"], float); e = np.array(W[0]["b"], float) - a; n = np.array([e[1], -e[0]])
    return W if n @ (np.array([an / 2, al / 2]) - a) > 0 else [dict(nombre=w["nombre"], a=w["b"], b=w["a"]) for w in W]      # las paredes miran hacia dentro


def ban(cx, cy, sx, sy, **k): return dict(tipo="banera", frente="y0", caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=0.6), **k)


def test_de_pared_a_pared():
    o = ban(0.85, 2.02, 1.5, 0.7); r = banos.arrimar(o, cuarto(1.7, 2.45)); b = o["caja"]; assert r and abs(b["sx"] - 1.7) < 1e-6 and abs(b["cx"] - 0.85) < 1e-6 and abs(b["cy"] + b["sy"] / 2 - 2.45) < 1e-6 and abs(b["cy"] - b["sy"] / 2 - 1.67) < 1e-6


def test_lo_que_no_toca():
    o = ban(0.85, 2.0, 1.5, 0.7, repisa=dict(izq=.1)); assert not banos.arrimar(o, cuarto(1.7, 2.45)) and o["caja"]["sx"] == 1.5
    o = ban(0.85, 2.0, 1.5, 0.7, estilo="ducha"); assert not banos.arrimar(o, cuarto(1.7, 2.45))
    o = ban(0.80, 2.10, 1.5, 0.7); banos.arrimar(o, cuarto(3.0, 2.45)); assert abs(o["caja"]["sx"] - 1.55) < 1e-6      # por la otra punta hay sitio: no se estira


def test_la_exenta_no_atraviesa_la_pared():
    o = ban(0.65, 2.0, 1.3, 0.9, estilo="exenta"); assert banos.arrimar(o, cuarto(3.0, 2.45)); b = o["caja"]; assert b["cx"] - 0.70 > 0.029 and 2.45 - (b["cy"] + 0.42) > 0.089
    o = ban(1.5, 1.2, 1.6, 0.8, estilo="exenta"); assert not banos.arrimar(o, cuarto(3.0, 2.45))


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
