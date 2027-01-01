"""(1 ene 2027) solo vídeo: la nota de las posiciones y la elección de fotogramas"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "banco", "solo_video"))
import posiciones as P


def test_encaja_girado_y_a_otro_tamano_sin_que_manden_los_locos():
    r = np.random.default_rng(0); A = r.normal(size=(60, 3)) * [3, 2, .3]; a = .7; Q = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); B = (A - [1, 2, 3]) @ Q / 2.5; B[:6] += 4
    e, s = P.encajar(B, A); assert abs(s - 2.5) < .01 and np.median(e) < 1e-3 and (e[:6] > 1).all()


def test_escoge_la_menos_movida():
    assert P.escoger([1, 5, 2, 9, 1, 1, 3], 3) == [1, 3, 6]
    i = np.tile([[0, 255], [255, 0]], (20, 20)); assert P.nitidez(i) > P.nitidez(i * .2 + 90)


def test_recorrido(tmp_path):
    f = tmp_path / "t"; f.write_text("1.0 0 0 1.5707963 1 0 0\n2.0 0 0 0 1 2 3\n"); T, C = P.recorrido(f); assert np.allclose(C, [[0, 1, 0], [-1, -2, -3]], atol=1e-5) and T[1] == 2
