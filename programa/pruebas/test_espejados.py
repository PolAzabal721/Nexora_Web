import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import espejados


class T: log = staticmethod(lambda *a: None)


def _comoda(techo=True): return dict(tipo="armario", nombre="c", caja=dict(z0=0.0, z1=1.5), madera=True, paneles=[dict(u0=0, u1=1, v0=i * .2, v1=i * .2 + .2, tipo="cajon", color=[210, 171, 122]) for i in range(3)] + ([dict(u0=0, u1=1, v0=.6, v1=1.0, tipo="hueco")] if techo else []))


def test_de_espejo_y_a_su_altura():
    o = _comoda(); assert espejados.poner(T, [o], None, None, lambda o: dict(espejo=.98)) == 1; assert abs(o["caja"]["z1"] - .9) < 1e-6 and len(o["paneles"]) == 3 and abs(o["paneles"][-1]["v1"] - 1) < 1e-6 and o["espejado"] and not o["madera"]


def test_la_de_madera_no_se_toca():
    o = _comoda(); assert espejados.poner(T, [o], None, None, lambda o: dict(espejo=.25)) == 0 and o["caja"]["z1"] == 1.5 and o["madera"]
