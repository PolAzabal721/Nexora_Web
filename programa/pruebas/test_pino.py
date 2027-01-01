"""(1 ene) la madera de pino lleva sus nudos; los muebles del mismo tono van con ella, los de otra madera no"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import catalogo, pino


def test_cuales():
    a, b = [200, 150, 90], [90, 60, 40]; assert pino.cuales([.9, .4, .2, .5], [a, a, a, b]) == [0, 1] and pino.cuales([.5, .5], [a, a]) == []


def test_poner():
    catalogo.material = lambda i, vertical=False: dict(color="x", m=1.05); m = lambda **k: dict(tipo="armario", color=[200, 150, 90], madera=True, **k); e = dict(objetos=[m(), m(chapa="oak"), dict(tipo="silla", color=[1, 1, 1], madera=True)])
    u = dict(tipo="armario", color=[200, 150, 90], madera=False, paneles=[dict(tipo="puerta")]); v = dict(u, paneles=[dict(tipo="puerta")]); q = dict(objetos=[u, v]); assert pino.poner(types.SimpleNamespace(log=lambda s: None), q, [], None, [.89, .65]) == 1 and u["madera"] and u["paneles"][0]["madera"] and not v["madera"]      # el que pasaba por lacado
    assert pino.poner(types.SimpleNamespace(log=lambda s: None), e, [], None, [.8, .1]) == 1 and e["objetos"][0]["chapa"] == pino.TABLA and e["objetos"][1]["chapa"] == "oak" and f"cat:{pino.TABLA}|v" in e["materiales"]


def test_esta_en_el_catalogo():
    r = catalogo.lista()[pino.TABLA]; assert r["fuente"] == "ph" and r["tipo"] == "pino"


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
