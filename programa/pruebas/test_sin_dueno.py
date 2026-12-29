"""(29 dic) lo que la cámara vio y nadie dibuja: el bulto, su medida y que no se ponga dos veces"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLANTA = [[-2, 2], [2, 2], [2, -2], [-2, -2]]; PAREDES = [((-2, 2), (2, 2)), ((2, 2), (2, -2)), ((2, -2), (-2, -2)), ((-2, -2), (-2, 2))]


class _T:
    def log(self, m): pass


def _r(P, n=6): return np.concatenate([np.repeat([[0.1 * i, -1.5, 1.4]], len(P), 0) for i in range(n)]), np.concatenate([P] * n), np.repeat(np.arange(n), len(P))


def _lamina(p, e, an, z0, z1): u, z = np.meshgrid(np.arange(-an / 2, an / 2, 0.04), np.arange(z0, z1, 0.05)); return np.stack([p[0] + u.ravel() * e[0], p[1] + u.ravel() * e[1], z.ravel()], 1)


def test_solo_lo_que_no_es_de_nada():
    import sin_dueno as s
    pared, mueble, bulto = _lamina((0, 1.98), (1, 0), 3, 0.1, 2.2), _lamina((-1, 1.4), (1, 0), 0.8, 0.1, 0.9), _lamina((1, 0.5), (0, 1), 1.2, 0.2, 0.9); O = [dict(id=0, tipo="mueble_bajo", caja=dict(cx=-1, cy=1.6, sx=0.9, sy=0.4, yaw=0, z0=0, z1=0.95))]
    B = s.bultos(_r(np.concatenate([pared, mueble, bulto])), PAREDES, O, PLANTA, 2.5); assert len(B) == 1 and abs(B[0]["caja"]["cx"] - 1) < 0.1 and abs(B[0]["caja"]["sy"] - 1.15) < 0.15


def test_puerta_abierta():
    import sin_dueno as s
    e = (math.cos(0.9), math.sin(0.9)); b = s.hoja(_lamina((0.5, 0.5), e, 0.75, 0.2, 2.0)); assert b and abs(b["sx"] - 0.75) < 0.08 and abs(math.remainder(b["yaw"] - 0.9, math.pi)) < 0.05 and 1.9 < b["z1"] < 2.11
    assert s.hoja(_lamina((0.5, 0.5), e, 0.75, 0.2, 1.0)) is None and s.hoja(_lamina((0.5, 0.5), e, 1.9, 0.2, 2.0)) is None      # un mueble bajo; una pared


def test_cajas():
    import sin_dueno as s
    X = _lamina((1.4, 0), (0, 1), 1.8, 0.15, 0.6); C = np.repeat([[0.0, 0.0, 1.4]], len(X), 0); g = dict(X=X, C=C, caja=dict(cx=1.4, cy=0, sx=0.05, sy=1.8, yaw=0.0, z0=0.15, z1=0.6))
    b = s.caja_de("mueble_bajo", g, PAREDES, 2.5); assert abs(b["sx"] - 1.8) < 0.05 and 0.4 < b["sy"] < 0.62 and b["cx"] > 1.55 and b["z0"] == 0.0      # hacia la pared, no hacia la cámara
    X = _lamina((0, 1.88), (1, 0), 0.9, 0.2, 0.75); g = dict(X=X, C=np.repeat([[0.0, 0.0, 1.4]], len(X), 0), caja=dict(cx=0, cy=1.88, sx=0.9, sy=0.05, yaw=0.0, z0=0.2, z1=0.75)); b = s.caja_de("radiador", g, PAREDES, 2.5); assert b["cy"] < 2.0 and b["cy"] > 1.9 and abs(b["sx"] - 0.9) < 0.1
    assert s.caja_de("radiador", dict(g, X=X - [0, 1.5, 0], caja=dict(g["caja"], cy=0.38)), PAREDES, 2.5) is None      # en medio de la habitación no hay radiadores
    assert s._choca(b, [dict(tipo="radiador", caja=dict(b))]) and not s._choca(b, [dict(tipo="mesa", caja=dict(b, cy=0.0))])
