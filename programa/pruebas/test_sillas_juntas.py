"""(29 dic) seis sillas iguales votan juntas su color"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _T:
    def log(self, m): pass


def _l(cs, rgb): return [(dict(tipo="silla", color=[125, 114, 87]), dict(color=c, rgb=r)) for c, r in zip(cs, rgb)]


def test_votan_juntas():
    import colores_vistos as v
    L = _l(["marrón claro", "marrón", "marrón claro", "amarillo", "marrón"], [[165, 133, 81], [97, 75, 43], [152, 123, 81], [166, 133, 72], [98, 72, 40]]); assert v.juntas(_T(), "concha", L) == 5 and all(o["color"] == [152, 123, 72] for o, _ in L)


def test_si_no_se_ponen_de_acuerdo_no():
    import colores_vistos as v
    L = _l(["gris", "marrón", "blanco", "gris"], [[150, 150, 150], [97, 75, 43], [220, 220, 220], [140, 140, 140]]); assert v.juntas(_T(), "concha", L) == 0 and v.juntas(_T(), "concha", L[:2]) == 0
