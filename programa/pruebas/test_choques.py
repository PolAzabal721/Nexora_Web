import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import choques as ch


class T:
    def __init__(s): s.L = []
    def log(s, x): s.L.append(x)


def mueble(i, tipo, cx, cy, sx, sy, z0=0.0, z1=0.9, yaw=0.0, **k): return dict(id=i, tipo=tipo, nombre=f"{tipo} {i}", caja=dict(cx=cx, cy=cy, sx=sx, sy=sy, yaw=yaw, z0=z0, z1=z1), **k)
def cosa(tipo, x, y, an, al, fo=None, de="suelo", z=0.0): return dict(tipo=tipo, x=x, y=y, z=z, an=an, al=al, fo=fo or an, yaw=0.0, de=de)
def tocan(a, b): return ch.choque(ch.volumenes(a), ch.volumenes(b))[0]


def test_la_papelera_sale_de_la_isla_y_la_isla_no_se_mueve():
    isla = mueble(1, "armario", 0, 0, 0.81, 1.32); p = cosa("papelera", -0.02, 0.76, 0.42, 0.75); e = dict(objetos=[isla], cosas=[p]); assert tocan(isla, p) > 0.1
    assert ch.separar(T(), e) == 1 and tocan(isla, p) < 0.012 and isla["caja"]["cx"] == 0 and abs(p["x"] + 0.02) < 0.02 and 0.86 < p["y"] < 0.9


def test_lo_de_encima_va_con_su_mesita_y_nada_sale_de_casa():
    s = mueble(1, "sofa", 0, 0, 2.0, 0.9); m = mueble(2, "mesita", 0.2, 0.6, 0.5, 0.5, z1=0.45); j = cosa("jarron", 0.2, 0.6, 0.12, 0.3, de=2, z=0.45); e = dict(objetos=[s, m], cosas=[j]); ch.separar(T(), e, lambda x, y: abs(x) < 3 and -1 < y < 3)
    assert tocan(s, m) < 0.012 and abs(j["x"] - m["caja"]["cx"]) < 1e-3 and abs(j["y"] - m["caja"]["cy"]) < 1e-3 and m["caja"]["cy"] > 0.69


def test_cabe_debajo_de_la_mesa_y_la_silla_se_mete():
    m = mueble(1, "mesa", 0, 0, 1.4, 0.8, z1=0.75); p = cosa("papelera", 0.3, 0.0, 0.25, 0.3); s = mueble(2, "silla", 0, 0.45, 0.45, 0.45); e = dict(objetos=[m, s], cosas=[p]); assert ch.separar(T(), e) == 0 and p["x"] == 0.3 and s["caja"]["cy"] == 0.45


def test_no_se_sale_de_la_habitacion():
    a = mueble(1, "armario", 0, 0, 1.0, 0.6); p = cosa("papelera", 0.0, 0.4, 0.3, 0.4); e = dict(objetos=[a], cosas=[p]); ch.separar(T(), e, lambda x, y: y < 0.55 and abs(x) < 0.55)
    assert not e["cosas"] or tocan(a, p) < 0.012 and p["y"] < 0.45


def test_dos_sillas_que_son_la_misma():
    a = mueble(1, "silla", 0, 0, 0.48, 0.48); b = mueble(2, "silla", 0.05, 0.02, 0.48, 0.48); w = mueble(3, "armario", 0, 0.6, 3.0, 0.6); v = mueble(4, "armario", 0, -0.6, 3.0, 0.6); e = dict(objetos=[w, v, a, b], cosas=[]); ch.separar(T(), e, lambda x, y: abs(x) < 0.4)
    assert sum(o["tipo"] == "silla" for o in e["objetos"]) == 1


def test_una_lampara_de_mesa_no_choca_con_su_mesa():
    m = mueble(1, "mueble_bajo", 0, 0, 1.2, 0.5, z1=0.8); l = mueble(2, "lampara_pie", 0.3, 0, 0.3, 0.3, z0=0.77, z1=1.4); e = dict(objetos=[m, l], cosas=[]); assert ch.separar(T(), e) == 0


def test_una_lampara_metida_en_un_mueble_y_en_la_pared_no_se_pone():
    a = mueble(1, "armario", 0, 0, 2.0, 0.6); l = mueble(2, "lampara_pie", 0.5, 0.35, 0.3, 0.3, z1=1.4); e = dict(objetos=[a, l], cosas=[]); ch.separar(T(), e, lambda x, y: abs(x) < 1.05 and -0.35 < y < 0.32); assert [o["id"] for o in e["objetos"]] == [1]
