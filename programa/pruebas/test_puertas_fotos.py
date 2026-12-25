"""Las puertas de las fotos sueltas: el recuadro se lleva a su pared con sus medidas de verdad, hace falta verla desde dos sitios, y las puertas de un armario no son puertas de la casa."""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import puertas_fotos as pf

W = [dict(nombre="pared_n", a=[-2.0, 0.0], b=[2.0, 0.0]), dict(nombre="pared_e", a=[2.0, 0.0], b=[2.0, -5.0])]


class Cam:
    """en C, mirando hacia ang grados (0 = al norte), derecha y a la altura del pecho"""
    def __init__(s, x, y, ang, z=1.5): a = math.radians(ang); f = np.array([math.sin(a), math.cos(a), 0]); s.C = np.array([x, y, z]); s.R = np.array([[math.cos(a), -math.sin(a), 0], [0, 0, -1.0], f]); s.w, s.h, s.fx, s.fy, s.cx, s.cy = 720, 960, 700.0, 700.0, 360.0, 480.0
    def px(s, p): q = s.R @ (np.asarray(p, float) - s.C); return s.cx + s.fx * q[0] / q[2], s.cy + s.fy * q[1] / q[2]


def caja(c, x0, x1, z0, z1):
    P = [c.px((x, 0, z)) for x in (x0, x1) for z in (z0, z1)]; u, v = [p[0] for p in P], [p[1] for p in P]; return (min(u) / c.w, max(u) / c.w, 1 - max(v) / c.h, 1 - min(v) / c.h)


def vista(c, i, x0=-0.4, x1=0.42, z0=0.0, z1=2.05, et="door", voto=0.5):
    q = pf.en_la_pared(c, 0, c.h, c.w, caja(c, x0, x1, z0, z1), W); return dict(q, voto=voto, et=et, foto=i, trozo=np.zeros((90, 40, 3), np.uint8))


def test_el_recuadro_va_a_su_pared_con_sus_medidas():
    for c in (Cam(0, -3.6, 0), Cam(-1.2, -3.0, 18), Cam(1.3, -3.2, -20)):
        q = vista(c, 0); assert q["pared"] == "pared_n" and abs(q["u0"] - 1.6) < .07 and abs(q["u1"] - 2.42) < .07 and abs(q["z1"] - 2.05) < .06 and abs(q["z0"]) < .06


def test_hacen_falta_dos_sitios_y_medidas_de_puerta():
    a, b = vista(Cam(0, -3.6, 0), 0), vista(Cam(-1.2, -3.0, 18), 30); assert pf.juntar([a], 2.5) == [] and pf.juntar([a, dict(a)], 2.5) == []      # dos recuadros de la misma foto son una
    d = pf.juntar([a, b], 2.5); assert len(d) == 1 and d[0]["fotos"] == 2 and abs(d[0]["u1"] - d[0]["u0"] - .82) < .08
    v = [vista(Cam(0, -3.6, 0), 0, z0=.95, z1=2.05), vista(Cam(-1.2, -3.0, 18), 30, z0=.95, z1=2.05)]; [q.update(lejos=-.4) for q in v]; assert pf.juntar(v, 2.5) == []      # un mueble alto de cocina: no llega abajo y está por delante de la pared


def test_un_armario_no_es_una_puerta():
    c = dict(pared="pared_n", u0=1.6, u1=2.4, z1=2.05); w = W[0]; ar = dict(tipo="armario", nombre="armario", caja=dict(cx=0.0, cy=-.3, sx=1.2, sy=.6, yaw=0.0, z0=0.0, z1=2.1)); assert pf.libre(c, w, {}, []) is None and "armario" in pf.libre(c, w, {}, [ar])
    assert pf.libre(c, w, {}, [dict(ar, caja=dict(ar["caja"], z1=.9))]) is None and pf.libre(c, w, dict(puerta=[dict(u0=1.5, u1=2.5, z0=0.0, z1=2.0, voto=.5)]), []) == "ya estaba" and pf.libre(dict(c, u1=4.4), w, {}, []) == "no cabe en la pared"


def test_un_trozo_de_puerta_no_quita_la_buena():
    c = dict(pared="pared_n", u0=1.6, u1=2.3, z1=2.05); w = W[0]
    for q in (dict(u0=1.6, u1=2.05, z0=.8, z1=1.9), dict(u0=1.6, u1=2.3, z0=.9, z1=1.7), dict(u0=1.6, u1=2.3, z0=0.0, z1=2.0, lleno=.3)):
        assert not pf.mide_como_puerta(dict(q, voto=.35)) and pf.libre(c, w, dict(puerta=[dict(q, voto=.35)]), []) is None
