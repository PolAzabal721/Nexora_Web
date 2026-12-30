import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import comprobar


class T: log = staticmethod(lambda *a: None)


def _corre(M, cerca, monkeypatch, lejos=0.6):
    monkeypatch.setattr(comprobar, "moldura", lambda c, e, m: (lejos, 6, "x")); esc = dict(molduras=M, paredes=[], medidas=dict(alto=2.5)); n = comprobar.molduras(T, esc, None, cerca=lambda *a: (cerca, 8)); return n, [m["z"] for m in esc["molduras"]]


def test_cinco_alturas_son_lamas(monkeypatch): assert _corre([dict(z=z, tipo="alta") for z in (1, 1.26, 1.58, 1.79, 2.21)] + [dict(z=2.5, tipo="techo")], .9, monkeypatch) == (5, [2.5])


def test_de_cerca_no_lo_es(monkeypatch): assert _corre([dict(z=2.26, tipo="alta")], .10, monkeypatch) == (1, [])


def test_las_de_verdad_se_quedan(monkeypatch):
    assert _corre([dict(z=2.46, tipo="alta")], .17, monkeypatch) == (0, [2.46]); assert _corre([dict(z=2.5, tipo="alta")], .08, monkeypatch, .86) == (0, [2.5])
