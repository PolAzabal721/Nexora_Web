"""(25 dic) Ventanas que llegan al suelo: con las respuestas de verdad de las casas miradas una a una."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cristaleras as c


def n(**k): return {**{q: 0.0 for q in c.CLASES}, **k}


CASAS = [("41159465 puerta de cuarterones al jardín", n(cristalera=0.71, paso=0.11, otro=0.08), 0.44, 0.52, "ventana"), ("41159465 paso a la cocina", n(paso=0.45, otro=0.25, cristalera=0.09), 0.06, 1.77, "paso"), ("42899220 ventana de noche", n(cristalera=0.37, paso=0.34, espejo=0.22), 0.81, 1.37, "ventana"),
         ("44358498 puerta del patio", n(cristalera=0.94, puerta=0.05), 0.60, 1.40, "ventana"), ("44358693 puerta de cristales del pasillo", n(puerta=0.57, cristalera=0.30, paso=0.12), 0.47, 0.73, "puerta"), ("45662884 cortina de flores", n(cortina=0.98, cristalera=0.01), 0.76, 0.56, "fuera"),
         ("45662987 cortina", n(cortina=0.99), 0.81, 0.44, "fuera"), ("45662987 cortina", n(cortina=0.93, cristalera=0.06), 0.96, 0.30, "fuera"), ("45662987 mirador", n(cristalera=0.84, cortina=0.16), 0.98, 1.29, "ventana"), ("47332187 pasillo", n(paso=0.89, cristalera=0.05), 0.24, 0.81, "paso"),
         ("47430236 puerta entornada", n(paso=0.83, otro=0.08, cristalera=0.04), 0.09, 0.77, "paso"), ("47430800 balcón", n(cristalera=0.60, cortina=0.37), 0.98, 0.67, "ventana"), ("48018838 paso", n(paso=0.70, espejo=0.12, otro=0.07), 0.31, 0.81, "paso")]


def test_cada_una_es_lo_que_es():
    for quien, k, vieja, an, es in CASAS: assert c.decidir(k, vieja, an) == es, quien


def test_la_mampara_y_los_azulejos_fuera():
    assert c.decidir(n(mampara=0.8, cristalera=0.1), 0.6, 1.0) == "fuera" and c.decidir(n(azulejo=0.7, mampara=0.2), 0.1, 1.4) == "fuera"


def test_el_paso_se_apunta_una_vez_y_las_altas_ni_se_miran():
    w = dict(nombre="pared_n", vanos=[dict(u0=1.0, u1=1.8, z1=2.0)]); V = [dict(u0=1.02, u1=1.85, z0=0.0, z1=2.0), dict(u0=2.5, u1=3.4, z0=0.0, z1=2.1), dict(u0=4.0, u1=5.0, z0=0.9, z1=2.0)]; visto = []
    def p(q): visto.append(q); return n(paso=0.9), 0.1
    v, pu = c.aclarar(w, V, [], p, lambda m: None); assert v == [V[2]] and len(visto) == 2 and len(w["vanos"]) == 2 and not pu


def test_la_puerta_pasa_a_las_puertas():
    w = dict(nombre="pared_n"); v, pu = c.aclarar(w, [dict(u0=1.0, u1=1.75, z0=0.0, z1=1.9, voto=0.4)], [], lambda q: (n(puerta=0.6, cristalera=0.3), 0.4), lambda m: None); assert not v and len(pu) == 1 and pu[0]["z0"] == 0.0
    v, pu = c.aclarar(w, [dict(u0=1.0, u1=1.75, z0=0.0, z1=1.9, voto=0.4)], [dict(u0=0.95, u1=1.8, z0=0, z1=2)], lambda q: (n(puerta=0.6, cristalera=0.3), 0.4), lambda m: None); assert not v and len(pu) == 1


def test_si_no_se_ve_se_deja():
    v, pu = c.aclarar(dict(nombre="p"), [dict(u0=0, u1=1, z0=0, z1=2)], [], lambda q: None, lambda m: None); assert len(v) == 1
