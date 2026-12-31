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
