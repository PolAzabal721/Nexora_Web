import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import asiento_foto as a


def cuadros(h=170, w=180):
    y, x = np.mgrid[:h, :w]; im = np.full((h, w, 3), (120, 140, 170), np.uint8); im[(x // 12) % 3 == 0] = (190, 60, 60); im[(y // 12) % 3 == 0] = (225, 225, 220); return im


def test_se_quita_lo_que_asoma_por_el_borde():
    im = cuadros(); im[:, :30] = (150, 120, 40); y0, y1, x0, x1 = a.solo_tela(im); assert 24 <= x0 <= 40 and x1 > 170 and y0 < 8 and y1 > 160


def test_si_todo_es_tela_no_se_recorta():
    y0, y1, x0, x1 = a.solo_tela(cuadros()); assert (y1 - y0) > 160 and (x1 - x0) > 170


def test_solo_con_dibujo():
    n = dict(dibujo=0.85, lisa=0.1, madera=0, otro=0.05); V = [(1, cuadros(), 0), (0.9, cuadros(), 1)]
    assert a.vale(n, V) and not a.vale(n, []); n = dict(dibujo=0.05, lisa=0.1, madera=0.6, otro=0.25); assert not a.vale(n, V) and a.vale(n, V, ya=True)
    r = np.random.default_rng(0).integers(0, 255, (170, 180, 3)).astype(np.uint8); assert not a.vale(n, [(1, cuadros(), 0), (1, r, 1)], ya=True)
