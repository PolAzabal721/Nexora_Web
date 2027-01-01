"""(1 ene, Pol) las sillas de una misma mesa, iguales, aunque la mesa se haya medido baja; y la dudosa, del modelo que más parece"""
import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sillas

t = types.SimpleNamespace(log=lambda s: None); n = [0]


def ob(tipo, x, y, sx, sy, z): n[0] += 1; return dict(id=n[0], tipo=tipo, caja=dict(cx=x, cy=y, sx=sx, sy=sy, yaw=0.0, z0=0.0, z1=z))


def seis(z): return [ob("mesa", 0, 0, 1.6, 0.85, z)] + [ob("silla", x, y, .5, .5, .82) for x in (-.5, 0, .5) for y in (-.6, .6)]


def test_la_mesa_baja():
    O = seis(0.42); assert len(sillas.grupos(O)) == 1 and sillas.mesas_de_comer(t, O) == 1 and O[0]["caja"]["z1"] == 0.74
    O = seis(0.42)[:3]; assert sillas.mesas_de_comer(t, O) == 0 and len(sillas.grupos(O)) == 1      # dos sillas: van juntas, pero la mesa no se sube
    O = seis(0.42)[:2]; assert len(sillas.grupos(O)) == 1 and sillas.mesas_de_comer(t, O) == 0
    O = seis(0.75); assert sillas.mesas_de_comer(t, O) == 0


def test_la_dudosa():
    K = list(sillas.QUE); sillas.bajas_y_anchas = lambda *a: None; sillas.cestos = lambda *a: None
    for q, v, sale in (("tubo", .24, "tubo"), ("chapa", .24, "tapizada"), ("concha", .15, "tapizada")):
        d = {k: (1 - v) / (len(K) - 1) for k in K}; d[q] = v; o = ob("silla", 0, 0, .5, .5, .82); sillas.mirar = lambda *a, **k: {o["id"]: (d, dict(lisa=1, capitone=0), 1)}; sillas.por_medidas = lambda o, d: d; sillas.poner(t, [o], [], None); assert o["estilo"] == sale, (q, v, o["estilo"])


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f()
    print("bien")
