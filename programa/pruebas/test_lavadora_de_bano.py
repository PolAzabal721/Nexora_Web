"""(1 ene) el aparato bajo de un baño es la lavadora; en una cocina no se toca"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import segunda_opinion as so


def ap(**k): return dict(id=1, tipo="electrodomestico", caja=dict(z0=0.0, z1=0.73), **k)


WC = dict(id=2, tipo="inodoro", caja=dict(z0=0, z1=0.8)); E = {1: dict(lavavajillas=.43, cocina=.26, lavadora=.17)}


def test_en_el_bano():
    o = ap(); assert so.del_bano(dict(objetos=[o, WC]), E) and o["estilo"] == "lavadora"
    o = ap(estilo="horno"); so.del_bano(dict(objetos=[o, WC]), {}); assert o["estilo"] == "lavadora"


def test_en_la_cocina_no():
    o = ap(); assert not so.del_bano(dict(objetos=[o]), E) and not so.del_bano(dict(objetos=[o, WC], encimeras=[1]), E)
    assert not so.del_bano(dict(objetos=[o, WC, dict(id=3, tipo="electrodomestico", estilo="nevera", caja=dict(z0=0, z1=1.8))]), E) and "estilo" not in o


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
