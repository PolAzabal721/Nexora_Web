"""(31 dic) casi todas las sillas de madera salían con el mismo respaldo de listones tumbados"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sillas

# (nota de arriba, nota de la silla entera, palillos al elegir el modelo) → lo que llevan de verdad (medido el 31 dic)
CASAS = {"42446595": (dict(pie=.02, tumbadas=.06, palillos=.10, pala=.58, entero=.10), dict(pie=.22, tumbadas=.48), .15, "pala"), "43896469": (dict(pie=.08, tumbadas=.13, palillos=.23, pala=.20, entero=.26), dict(pie=.27, tumbadas=.54), .43, "palillos"),
         "43828463": (dict(pie=.09, tumbadas=.15, palillos=.25, pala=.05, entero=.43), dict(pie=.33, tumbadas=.40), .61, "palillos"), "47334597": (dict(pie=.30, tumbadas=.21, palillos=.07, pala=.08, entero=.15), dict(pie=.40, tumbadas=.39), .15, "pie"),
         "41048172": (dict(pie=.23, tumbadas=.17, palillos=.13, pala=.10, entero=.26), dict(pie=.45, tumbadas=.31), .28, "pie"), "42899220": (dict(pie=.08, tumbadas=.67, palillos=.02, pala=.04, entero=.08), dict(pie=.15, tumbadas=.74), .14, None),
         "47670150": (dict(pie=.13, tumbadas=.32, palillos=.07, pala=.15, entero=.12), dict(pie=.20, tumbadas=.63), .16, None)}


def test_cada_una_con_su_respaldo():
    for c, (q, p, d, v) in CASAS.items(): assert sillas.que_respaldo(q, p, d) == v, c


def test_la_foto_donde_no_se_ve_cuenta_poco():
    a = dict(pie=.8, tumbadas=.1, palillos=0, pala=0, entero=0, otro=.1); b = dict(pie=0, tumbadas=.05, palillos=0, pala=0, entero=0, otro=.95); q = sillas.pesar([a, b, b, b]); assert q["pie"] > 0.7 and sillas.pesar([]) == {}


def test_el_cesto_no_es_una_silla():
    class T:
        def log(s, m): pass
    S = [dict(id=1, nombre="silla 1", caja=dict(z1=.84)), dict(id=2, nombre="silla 2", caja=dict(z1=.8))]; assert sillas.cestos(T(), S, None, None, notas=lambda o: 1.0 if o["id"] == 1 else 0.48) == 1
    assert S[0]["cesto"] and "cesto" not in S[1]
