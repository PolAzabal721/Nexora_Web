import re, os, sys
import numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, P)
S = open(os.path.join(P, "etapa_detalle.py"), encoding="utf8").read(); N = dict(np=np); exec(re.search(r"^def tapiceria\(.*?(?=^\S)", S, re.S | re.M).group(0), N); f = N["tapiceria"]
R = np.random.default_rng(2); q = lambda n, c, d=6: np.clip(np.array(c, float) * R.uniform(0.7, 1.1, (n, 1)) + R.normal(0, d, (n, 3)), 0, 255)
VERDE, ROBLE = [122, 124, 86], [185, 128, 70]


def test_asiento_verde_marco_de_roble():
    m = f(np.r_[q(150, VERDE), q(100, ROBLE)], np.r_[q(120, VERDE), q(150, ROBLE)]); assert m is not None and m[1] >= 0.97 * m[0] and m[2] < 0.8 * m[1]


def test_toda_de_madera(): assert f(q(200, ROBLE), q(200, ROBLE)) is None
def test_pared_blanca_detras(): assert f(np.r_[q(120, [240, 238, 232]), q(150, ROBLE)], q(200, ROBLE)) is None


def test_escritorio_con_papeles():
    import tapas
    assert tapas.papeles_azulados([177, 212, 252], [99, 65, 33]) and not tapas.papeles_azulados([90, 140, 210], [99, 65, 33]) and not tapas.papeles_azulados([177, 212, 252], [230, 230, 230])
