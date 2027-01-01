import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import blandura as b


class T:
    def log(self, *a): pass


def test_solo_sofas_y_sillones():
    O = [dict(tipo="sofa"), dict(tipo="sillon"), dict(tipo="mesa")]; assert b.poner(T(), O, [], None, notas=lambda o: dict(firme=0.1, blanda=0.4, arrugada=0.5)) == 2 and O[0]["blandura"] == 0.7 and "blandura" not in O[2]


def test_del_recto_al_arrugado():
    assert b.nota(dict(firme=0.9, blanda=0.1, arrugada=0.0)) < 0.1 < b.nota(dict(firme=0.2, blanda=0.7, arrugada=0.1)) < b.nota(dict(firme=0, blanda=0.1, arrugada=0.9))


def test_sin_fotos_se_queda_como_estaba():
    O = [dict(tipo="sofa")]; assert b.poner(T(), O, [], None, notas=lambda o: None) == 0 and "blandura" not in O[0]


def test_el_cojin_no_se_estampa_en_el_asiento():
    import numpy as np
    im = np.full((60, 100, 3), 120, np.uint8); im[20:40, 30:60] = (250, 10, 10); S = np.full((60, 100), 0.45); S[18:42, 28:62] = 0.70; de = np.ones(S.shape, bool)
    q, v = b.sin_cojines(im, S, 0.45, de); assert 0.8 < v < 0.95 and np.abs(q[30, 45].astype(int) - 120).max() < 15
    S[:] = 0.7; assert b.sin_cojines(im, S, 0.45, de)[1] < 0.05


def test_la_forma_medida():
    import numpy as np
    r = np.random.default_rng(0); X = np.c_[r.uniform(0, 1, 9000), r.uniform(0, 1, 9000), np.zeros(9000)]; X[:, 2] = np.where(X[:, 0] > 0.5, 0.8, 0.4); e = np.eye(3); Z, h = b.forma(X, np.zeros(3), e[0], e[1], e[2], 1.0, 1.0, 0.1, 1.0); assert h > 0.95 and abs(Z[5, 2] - 0.4) < 0.01 and abs(Z[5, -3] - 0.8) < 0.01


def test_lo_que_asoma_del_cojin_tampoco():
    import numpy as np
    im = np.full((80, 120, 3), 120, np.uint8); im[20:50, 30:70] = (240, 200, 20); S = np.full((80, 120), 0.45); S[20:44, 30:64] = 0.70; q, _ = b.sin_cojines(im, S, 0.45, np.ones(S.shape, bool)); assert np.abs(q[47, 67].astype(int) - 120).max() < 20 and np.abs(q[30, 45].astype(int) - 120).max() < 20
