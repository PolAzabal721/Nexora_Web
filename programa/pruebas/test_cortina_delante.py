"""(29 dic) la cortina larga cuelga por delante del radiador"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _casa(z0=0.02): return [dict(tipo="radiador", frente="x1", caja=dict(cx=-1.47, cy=-0.25, sx=0.105, sy=2.18, yaw=0.0, z0=0.16, z1=1.05)), dict(tipo="cortina", nombre="c", caja=dict(cx=-1.441, cy=-0.52, sx=0.9, sy=0.1, yaw=1.5707963, z0=z0, z1=2.49))]


def test_se_aparta():
    import sitio
    r, c = O = _casa(); assert sitio.cortina_delante(_T(), O) == 1 and c["caja"]["cx"] - 0.05 >= r["caja"]["cx"] + 0.0525 and c["caja"]["cx"] < -1.34 and abs(c["caja"]["cy"] + 0.52) < 1e-6


def test_la_corta_y_la_de_otra_pared_no():
    import sitio
    assert sitio.cortina_delante(_T(), _casa(1.0)) == 0
    O = _casa(); O[1]["caja"].update(cy=2.0); assert sitio.cortina_delante(_T(), O) == 0
    O = _casa(); O[1]["caja"].update(cx=1.5); assert sitio.cortina_delante(_T(), O) == 0
