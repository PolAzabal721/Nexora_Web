"""(1 ene) un baño no es una cocina: el lavabo y la lavadora no llevan encimera corrida; un estudio con cocina y bañera, sí"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina

Z = lambda z1=0.85: dict(z0=0.0, z1=z1); ob = lambda tipo, z1=0.85, **k: dict(tipo=tipo, caja=Z(z1), **k)


def test_bano():
    assert cocina.es_bano([ob("inodoro"), ob("lavabo"), ob("mueble_bajo"), ob("electrodomestico", estilo="lavadora")]) and cocina.es_bano([ob("banera"), ob("electrodomestico", 2.2, estilo="caldera")])
    e = dict(medidas=dict(caja=None), objetos=[ob("inodoro"), ob("lavabo"), ob("mueble_bajo")], _rincones=[1]); cocina.encimeras(types.SimpleNamespace(log=lambda s: None), e, []); assert e["encimeras"] == [] and "_rincones" not in e


def test_cocina():
    assert not cocina.es_bano([ob("lavabo"), ob("electrodomestico", estilo="lavadora")]) and not cocina.es_bano([ob("banera"), ob("electrodomestico", estilo="horno")]) and not cocina.es_bano([ob("inodoro"), ob("electrodomestico", 1.8)])


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f()
    print("bien")
