"""(26 dic) una cuadrícula que se repite no basta: los palmos de pared que se ven tienen que ser de azulejo"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import azulejo_fotos as af

t = types.SimpleNamespace(log=lambda s: None)
def casa(bano): al = lambda: dict(u0=0.0, u1=3.0, z1=1.8, color=[1, 2, 3]); return dict(medidas=dict(alto=2.7), objetos=[dict(tipo="inodoro")] if bano else [dict(tipo="mesa")], paredes=[dict(nombre="a", a=[0, 0], b=[3, 0], alicatado=al()), dict(nombre="b", a=[3, 0], b=[3, 3], alicatado=al()), dict(nombre="c", a=[3, 3], b=[0, 3], alicatado=dict(al(), por_fotos=True))])


def test_la_pared_pintada_se_queda_sin_azulejo():
    ve = lambda W, H: [("a", i, .9, .0) for i in range(8)] + [("b", i, .1, .8) for i in range(6)] + [("b", 8, .8, .1)]
    e = casa(False); assert af.comprobar(t, e, [], ve) == ["b"] and e["paredes"][0].get("alicatado") and e["paredes"][2].get("alicatado")
    e = casa(True); assert af.comprobar(t, e, [], ve) == ["b"]


def test_si_no_se_ve_en_un_bano_se_queda_y_en_otro_sitio_no():
    ve = lambda W, H: [("a", i, .9, .0) for i in range(4)]; e = casa(True); assert af.comprobar(t, e, [], ve) == []; e = casa(False); assert af.comprobar(t, e, [], ve) == ["b"]
    ve = lambda W, H: [("a", i, .1, .9) for i in range(70, 90)] + [("a", 0, .9, .1), ("a", 1, .9, .1)]; e = casa(True); assert af.comprobar(t, e, [], ve) == []      # la pintura de por encima no cuenta


if __name__ == "__main__": [f() for n, f in list(globals().items()) if n.startswith("test_")]; print("bien")
