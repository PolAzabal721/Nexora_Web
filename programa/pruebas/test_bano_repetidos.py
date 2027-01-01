"""(1 ene) un baño de 4 m² no tiene dos inodoros: el visto a través de la mampara, fuera; los dos lavabos con su mueble se quedan"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import banos

t = types.SimpleNamespace(log=lambda s: None); n = [0]


def ob(tipo, x, y, v, **k): n[0] += 1; return dict(dict(id=n[0], tipo=tipo, nombre=tipo, detecciones=v, caja=dict(cx=x, cy=y, sx=.5, sy=.5, z0=0, z1=.8)), **k)


def casa(l, *O): P = [(0, 0), (l, 0), (l, l), (0, l)]; return dict(objetos=list(O), paredes=[dict(a=P[i], b=P[(i + 1) % 4]) for i in range(4)])


def test_lo_del_cristal():
    m = ob("mueble_bajo", 0, 1, 6); m2 = ob("mueble_bajo", 1.9, .3, 4); e = casa(2, ob("inodoro", 0, 0, 27), ob("inodoro", 1, 1, 3), m, m2, ob("lavabo", 0, 1, 12, sobre=True, mueble=m["id"]), ob("lavabo", 1.8, .5, 9, sobre=True), ob("mueble_bajo", 2, 2, 1, nombre="mueble del rincón"))
    assert len(banos.repetidos(t, e)) == 4 and sorted(o["tipo"] for o in e["objetos"]) == ["inodoro", "lavabo", "mueble_bajo"]


def test_lo_de_verdad():
    a, b = ob("mueble_bajo", 0, 0, 20), ob("mueble_bajo", 0, 1, 20); O = (ob("inodoro", 1, 1, 9), a, b, ob("lavabo", 0, 0, 16, sobre=True, mueble=a["id"]), ob("lavabo", 0, 1, 15, sobre=True, mueble=b["id"])); assert not banos.repetidos(t, casa(2.5, *O))
    assert not banos.repetidos(t, casa(4, ob("inodoro", 1, 1, 9), ob("inodoro", 3, 3, 2))) and not banos.repetidos(t, casa(2, ob("inodoro", 1, 1, 9), ob("lavabo", 0, 1, 3)))


if __name__ == "__main__":
    for n_, f in list(globals().items()):
        if n_.startswith("test_"): f()
    print("bien")
