"""(26 dic) los espejos que no son un rectángulo"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import contornos

PX = 200


def _octogono(an=0.60, al=0.90, c=0.15, m=0.10):
    h, w = int((al + 2 * m) * PX), int((an + 2 * m) * PX); y, x = np.mgrid[0:h, 0:w]; u, v = np.abs((x + 0.5) / PX - w / PX / 2), np.abs((y + 0.5) / PX - h / PX / 2); return (u < an / 2) & (v < al / 2) & (u + v < an / 2 + al / 2 - c)


def _arco(an=0.60, al=1.00, m=0.10):
    h, w = int((al + 2 * m) * PX), int((an + 2 * m) * PX); y, x = np.mgrid[0:h, 0:w]; u, v = (x + 0.5) / PX - w / PX / 2, h / PX - m - (y + 0.5) / PX; r = an / 2; return (np.abs(u) < r) & (v > 0) & ((v < al - r) | (u ** 2 + (v - al + r) ** 2 < r ** 2))


def test_octogono_y_arco():
    im = np.full((*_octogono().shape, 3), 200, np.uint8); p = contornos.del_espejo(im, PX, 0.10, silueta=lambda z, c: _octogono()); assert p and abs(p["alto"] - 0.90) < 0.02 and abs(2 * max(q[1] for q in p["puntos"]) - 0.60) < 0.02 and abs(2 * p["puntos"][0][1] - 0.30) < 0.05 and len(p["puntos"]) <= 8, p
    im = np.full((*_arco().shape, 3), 200, np.uint8); p = contornos.del_espejo(im, PX, 0.10, silueta=lambda z, c: _arco()); assert p and abs(2 * p["puntos"][0][1] - 0.60) < 0.02 and p["puntos"][-1][1] < 0.08, p


def test_un_rectangulo_no_y_un_brillo_no_lo_deforma():
    r = np.zeros((220, 160), bool); r[20:200, 20:140] = True; im = np.full((220, 160, 3), 200, np.uint8); assert contornos.del_espejo(im, PX, 0.10, silueta=lambda z, c: r) is None
    M = _octogono(); M[90:120, -45:] = False; p = contornos.perfil(M, PX); q = contornos.perfil(_octogono(), PX); a, b = (np.interp(np.linspace(0.02, 0.98, 60), [k for k, _ in z["puntos"]], [v for _, v in z["puntos"]]) for z in (p, q)); assert np.median(np.abs(a - b)) < 0.005 and np.abs(a - b).max() < 0.09


def test_el_cristal_va_metido_en_el_marco():
    p = contornos.perfil(_octogono(), PX); T = contornos.marco_de(p, 0.04); assert T and abs(max(b for _, b in T) - 0.26) < 0.01 and T[0][0] > 0.03 and T[-1][0] < 0.87, T


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)
