"""Las toallas: solo se cuelgan de algo que pueda sostenerlas y que esté en el dibujo, en su sitio y mirando hacia fuera; unos papeles o una muestra de pintura no son toallas."""
import os, sys, math
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import menudo, toallas


class T:
    def __init__(s): s.r = []
    def log(s, m): s.r.append(m)


def _g(x, y, z, an=0.35, al=0.45): return dict(X=np.array([x, y, z]), an=an, al=al, votos={"towel": 5}, tipo="towel", veces=6, vistas=9, voto=0.8, L=[])


def _con(G, objs, p):
    E = dict(medidas=dict(alto=2.5), objetos=objs, paredes=[dict(nombre="pared_n", a=[0.0, 3.0], b=[4.0, 3.0])]); a = menudo.agrupar; menudo.agrupar = lambda cams, D, clases=None, familias=None: G; t = T()
    try: return toallas.poner(t, E, [], {1: []}, notas=lambda g: p), E, t
    finally: menudo.agrupar = a


SI = dict(colgada=0.9, gancho=0.05, suelo=0.02, doblada=0.01, cesto=0.01, nada=0.01)


def test_del_toallero_del_horno_y_de_la_banera():
    R = dict(id=1, tipo="radiador", nombre="radiador", clase="toallero", detras=1, caja=dict(cx=1.0, cy=2.94, sx=0.5, sy=0.12, yaw=0.0, z0=0.3, z1=1.6)); O = dict(id=2, tipo="electrodomestico", nombre="horno", estilo="cocina", frente="y0", caja=dict(cx=2.0, cy=2.7, sx=0.6, sy=0.6, yaw=0.0, z0=0.0, z1=0.9)); B = dict(id=3, tipo="banera", nombre="bañera", frente="y0", caja=dict(cx=3.2, cy=2.6, sx=1.6, sy=0.7, yaw=0.0, z0=0.0, z1=0.56))
    n, E, t = _con([_g(1.02, 2.85, 1.2), _g(2.0, 2.36, 0.55, an=0.25, al=0.3), _g(3.0, 2.24, 0.45, an=0.24, al=0.24)], [R, O, B], SI); assert n == 3
    a, h, b = R["toallas"][0], O["toallas"][0], B["toallas"][0]; assert a["hacia"] == [0, -1] and abs(a["z"] - 1.425) < 0.01 and -0.06 < a["y"] < 0 and h["hacia"] == [0, -1] and abs(h["z"] - 0.73) < 0.01 and h["y"] < -0.3 and b["hacia"] == [0, -1] and abs(b["y"] + 0.328) < 0.01 and b["z"] == 0.56


def test_si_no_hay_de_que_colgarla_o_no_es_una_toalla_no_sale():
    assert _con([_g(2.0, 1.2, 1.2)], [], SI)[0] == 0 and _con([_g(1.0, 2.95, 1.2)], [], SI)[0] == 0      # suelta en el aire, o en la pared sin gancho
    R = dict(id=1, tipo="radiador", nombre="radiador", clase="toallero", caja=dict(cx=1.0, cy=2.94, sx=0.5, sy=0.12, yaw=0.0, z0=0.3, z1=1.6)); assert _con([_g(1.0, 2.86, 1.2)], [R], dict(SI, colgada=0.1, nada=0.8))[0] == 0


def test_del_gancho_a_la_pared():
    n, E, t = _con([_g(1.0, 2.95, 1.2)], [], dict(SI, colgada=0.35, gancho=0.55)); d = E["paredes"][0]["detalles"]; assert n == 1 and d[0]["que"] == "toalla" and abs(d[0]["u"] - 1.0) < 0.01 and abs(d[0]["z"] - 1.425) < 0.01
