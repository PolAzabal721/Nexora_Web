"""(30 dic) la puerta doble del comedor 41392198"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = dict(nombre="p", a=[0.0, 0.0], b=[3.3, 0.0]); Q = dict(voto=.46, u0=.86, u1=2.47, z0=0.0, z1=1.92, lleno=1.0)


def _pared(j=1.67):
    I = np.full((384, 528, 3), 190, np.uint8); I[384 - 307:, int(.86 * 160):int(2.47 * 160)] = 225; I[384 - 307:, int(j * 160) - 1:int(j * 160) + 1] = 120; return I


def _mira(nota, objs=(), q=Q, ven=()):
    import puertas_dobles as p
    return p.mirar(W, dict(puerta=[q]), list(ven), [], _pared(), 160, 2.4, objs, lambda t, C: dict({k: .01 for k in C}, **nota), lambda *a: None)[1]


def test_dos_hojas_por_su_junta():
    r = _mira(dict(doble=.98)); assert [q["hoja"] for q in r] == ["izq", "der"] and abs(r[0]["u1"] - 1.67) < .03 and r[0]["u1"] == r[1]["u0"]


def test_ni_un_armario_ni_una_cristalera_ni_una_sola():
    assert not _mira(dict(armario=.9)) and not _mira(dict(cristal=.7, doble=.25)) and not _mira(dict(doble=.98), objs=[(.8, 2.4, "armario")])
    assert not _mira(dict(doble=.98), q=dict(Q, u1=1.7)) and not _mira(dict(doble=.98), ven=[dict(u0=1.0, u1=2.0, z0=0.0, z1=2.0)])


def test_el_asa_va_hacia_el_medio():
    import puertas_dobles as p
    I = np.full((400, 170, 3), 225, np.uint8); I[190:230, 150:156] = (90, 70, 40); D = lambda i, t: [("door handle", .5, 150 / 170, 156 / 170, 170 / 400, 210 / 400)]
    a = p.tirador(I, .81, 1.92, "izq", D); assert a["tipo"] == "asa" and a["lado"] == 1 and a["color"][2] < 80 and p.tirador(I, .81, 1.92, "der", D) is None


def test_las_dos_hojas_son_espejo():
    import puertas_dobles as p
    i = dict(hoja="izq", u0=.86, u1=1.66, plafones=[[.1, .3, .2, .7], [.5, .7, .2, .7]], manilla=dict(tipo="asa", z=1.0, alto=.2, lado=1), color=[235] * 3, estilo="plafones"); d = dict(hoja="der", u0=1.66, u1=2.46, plafones=[[.1, .28, .1, .6]], estilo="lisa")
    assert p.hermanar([i, d]) == 1 and len(d["plafones"]) == 2 and d["estilo"] == "plafones" and d["manilla"]["lado"] == 0 and i["manilla"]["lado"] == 1
