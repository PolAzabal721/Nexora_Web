# (31 dic) la mesa con mantel que salía de escritorio con cajones (42899650), y la redonda con mantel, sin mantel
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import mesas


def _fijo(monkeypatch, v):
    import plantas, verificador
    monkeypatch.setattr(verificador, "_siglip", lambda: None); monkeypatch.setattr(plantas, "_notas", lambda M, I, Q: {"mantel": v, "camino": 0.1, "desnuda": 0.9 - v})


def test_con_mantel_que_cuelga(monkeypatch):
    _fijo(monkeypatch, 0.76); assert mesas.con_faldon([1])[0]


def test_el_escritorio_de_verdad_sigue_con_sus_cajones(monkeypatch):
    _fijo(monkeypatch, 0.27); assert not mesas.con_faldon([1])[0]


def test_sin_fotos_no_se_opina():
    assert mesas.con_faldon([]) == (False, 0.0)
