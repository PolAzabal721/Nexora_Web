import re, os
S = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "etapa_detalle.py"), encoding="utf8").read(); N = {}; exec(re.search(r"^def rodapie_como_la_pared\(.*?(?=^\S)", S, re.S | re.M).group(0), N); f = N["rodapie_como_la_pared"]
r = lambda claro, tinte, largo, fotos: dict(claro=claro, tinte=tinte, largo=largo, fotos=fotos)


def test_42445670(): assert f([r(1.02, 1.05, 0.8, 9), r(1.05, 1.03, 0.5, 7), r(0.82, 0.98, 0.5, 7), r(0.36, 2.79, 0.5, 5)])
def test_de_madera(): assert not f([r(0.5, 1.6, 2.0, 9), r(0.45, 1.8, 1.5, 7), r(0.95, 1.02, 0.6, 7)])
def test_una_sola_no_basta(): assert not f([r(1.0, 1.0, 2.0, 9)])
