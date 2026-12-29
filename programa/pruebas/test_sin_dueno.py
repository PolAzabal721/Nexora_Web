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


def test_silla_a_su_bulto():
    import sin_dueno as s
    X = np.concatenate([_lamina((0.0, 0.5), (1, 0), 0.45, 0.4, 1.1), _lamina((0.0, 0.3), (1, 0), 0.45, 0.35, 0.5)]); fondo = _lamina((0.35, 1.9), (1, 0), 2.6, 0.1, 1.2); C, P, N = _r(np.concatenate([X, fondo])); g = dict(X=X, C=C[:len(X)], caja=dict(cx=0.0, cy=0.4, sx=0.45, sy=0.25, yaw=0.0, z0=0.35, z1=1.1))
    o = dict(id=0, tipo="silla", caja=dict(cx=0.55, cy=0.45, sx=0.45, sy=0.45, yaw=0.0, z0=0.0, z1=1.0)); assert s.recolocar(_T(), g, [o], (C, P, N)) and abs(o["caja"]["cx"]) < 0.25
    o = dict(id=0, tipo="silla", caja=dict(cx=1.4, cy=0.45, sx=0.45, sy=0.45, yaw=0.0, z0=0.0, z1=1.0)); assert not s.recolocar(_T(), g, [o], (C, P, N)) and o["caja"]["cx"] == 1.4      # demasiado lejos: es otra


def test_alfombra_de_una_foto():
    import alfombras_vistas as av, inspect
    assert "de_una" in inspect.getsource(av.buscar) and av.de_una([], None, {}, [dict(lleno=0.95, veces=3)], 10) == [dict(lleno=0.95, veces=3)]


def test_piano_de_cola_con_su_teclado():
    import cv2, sin_dueno as s
    S = s.silueta_piano(1.8); G = np.zeros((120, 120), np.uint8); cv2.fillPoly(G, [np.round((S / 0.02 + 60)).astype(np.int32)], 1); y, x = np.nonzero(G); L = np.stack([(x - 60) * 0.02, (y - 60) * 0.02], 1)
    for t in (0.4, 2.0, -1.9):
        c, n = math.cos(t), math.sin(t); Q = L @ np.array([[c, n], [-n, c]]) + [1.0, -0.5]; X = np.c_[Q, np.where(np.arange(len(Q)) % 5 == 0, 1.3, 0.9)]; a, b = X.min(0), X.max(0); g = dict(X=X, C=np.zeros_like(X), caja=dict(cx=(a[0] + b[0]) / 2, cy=(a[1] + b[1]) / 2, sx=b[0] - a[0], sy=b[1] - a[1], yaw=0.0, z0=0.2, z1=1.3)); r = s.piano(g)
        assert r and abs(math.remainder(r["yaw"] - t, 2 * math.pi)) < 0.2 and math.hypot(r["cx"] - 1.0, r["cy"] + 0.5) < 0.15 and abs(r["sy"] - 1.8) < 0.26


def test_espejo_de_pie():
    import sin_dueno as s
    e = (math.cos(0.5), math.sin(0.5)); X = np.concatenate([_lamina((0.5 + k * 0.25 * e[0], 0.5 + k * 0.25 * e[1]), e, 0.05, 0.15, 1.6) for k in (-1, 1)] * 3); g = dict(X=X[X[:, 2] < 0.6], C=X); b = s.espejo_de_pie(g, _r(X), PAREDES, 2.5); assert b and abs(math.remainder(b["yaw"] - 0.5, math.pi)) < 0.1 and 0.42 <= b["sx"] < 0.62 and 1.45 < b["z1"] < 1.7


def test_el_piano_dibujado_y_el_buscado_son_el_mismo():
    d = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a, b = open(os.path.join(d, "modelos_grandes.py"), encoding="utf8").read(), open(os.path.join(d, "sin_dueno.py"), encoding="utf8").read()
    for q in ("0.42 * L", "0.70 * L", "0.02, yf + 0.62 * L", "-0.16, yf + 0.97 * L"): assert q in a and q in b
