import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import filas, filetes

R = np.random.default_rng(0); W = dict(nombre="p", a=[4, 0], b=[0, 0])      # la habitación, hacia +y


class T: log = staticmethod(lambda *a: None)


def _nube(u0, u1, f=.5): u, z = R.uniform(0, 4, 60000), R.uniform(0, 2.4, 60000); return np.c_[4 - u, np.where((u > u0) & (u < u1) & (z < .85), f, 0.0) + R.normal(0, .005, 60000), z]


def _m(u0, u1, tipo="mueble_bajo", z1=.85, f=.5): return dict(tipo=tipo, nombre=tipo, caja=dict(cx=4 - (u0 + u1) / 2, cy=f / 2, sx=u1 - u0, sy=f, yaw=math.pi, z0=0.0, z1=z1))


def test_la_fila_entera_hasta_la_nevera():
    O = [_m(2.3, 3.2), _m(1.2, 1.75), _m(3.2, 3.9, "electrodomestico", 1.7, .65)]; assert filas.completar(T, O, [W], _nube(1.2, 3.2)) == 1; M = [o for o in O if o["tipo"] == "mueble_bajo"]; assert len(M) == 1; q = filas.en_pared(M[0], W); assert abs(q[0] - 1.2) < .1 and abs(q[1] - 3.2) < .1 and abs(math.cos(M[0]["caja"]["yaw"]) + 1) < 1e-6


def test_la_que_ya_esta_bien_no_se_toca(): O = [_m(1.2, 3.2), _m(3.2, 3.9, "electrodomestico", 1.7, .65)]; assert filas.completar(T, O, [W], _nube(1.2, 3.2)) == 0


def _puerta(con):
    a = np.full((280, 160, 3), (225, 200, 150), np.uint8)
    if con:
        for s in ((slice(22, 30), slice(22, 138)), (slice(250, 258), slice(22, 138)), (slice(22, 258), slice(22, 30)), (slice(22, 258), slice(130, 138))): a[s] = (140, 75, 25)
    return a


def test_filete():
    r = filetes.medir(_puerta(True)); assert r and abs(r["margen"] - 22 / 160) < .03 and abs(r["ancho"] - .05) < .025 and r["color"][0] < 175; assert filetes.medir(_puerta(False)) is None


def test_la_madera_y_el_mueble_de_enfrente():
    P = lambda n: [dict(tipo="puerta", u0=i / n, u1=(i + 1) / n, v0=0.0, v1=1.0, color=[240, 240, 200]) for i in range(n)]; f = lambda c, n: np.concatenate([_puerta(c)] * n, 1); F = dict(a=f(True, 3), b=f(True, 2), c=f(False, 2)); O = [dict(tipo="mueble_bajo", nombre=k, frente="y0", texturas=dict(y0=k), paneles=P(n), madera=k != "a", color=[240, 190, 120]) for k, n in (("a", 3), ("b", 2), ("c", 2))]
    assert filetes.poner(T, O, F.get) == 5 and O[0]["madera"] and not any("filete" in p for p in O[2]["paneles"])


def test_encimeras_de_madera():
    import cocina
    d = lambda m, s: (dict(madera=m, liso=1 - m, piedra=0), dict(madera=s, color=.3)); assert cocina.las_de_madera([d(.23, .31), d(.65, .40)], [[155, 136, 109], [224, 160, 91]]) == [1]; assert sorted(cocina.las_de_madera([d(.54, .43), d(.11, .25), d(.29, .49)], [[107, 92, 67], [110, 93, 72], [107, 89, 76]])) == [0, 1, 2]; assert cocina.las_de_madera([d(.47, .62), d(.06, .1)], [[95, 79, 60], [120, 118, 112]]) == []
