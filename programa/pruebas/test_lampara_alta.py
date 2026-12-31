import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_detalle as ed


class T:
    def log(self, *a): pass


def _e(z0, z1, *otros): return dict(medidas=dict(alto=3.6), paredes=[], objetos=[dict(id=1, tipo="lampara_techo", nombre="lámpara de techo", caja=dict(cx=1.0, cy=1.0, sx=0.3, sy=0.3, yaw=0.0, z0=z0, z1=z1)), *otros])


def test_la_que_empieza_a_dos_metros_cuelga(monkeypatch):
    monkeypatch.setattr(ed.techos_bajos, "alto_en", lambda *a: 3.6); e = _e(2.19, 2.54); ed.lamparas(T(), e); assert e["objetos"][0]["tipo"] == "lampara_techo"


def test_la_de_encima_de_una_mesa_no(monkeypatch):
    monkeypatch.setattr(ed.techos_bajos, "alto_en", lambda *a: 2.5); e = _e(0.7, 1.1, dict(id=2, tipo="mesa", nombre="mesa", caja=dict(cx=1.0, cy=1.0, sx=1.0, sy=0.6, yaw=0.0, z0=0.0, z1=0.7))); ed.lamparas(T(), e); assert e["objetos"][0]["tipo"] == "lampara_pie"


def test_encima_de_un_armario_tampoco(monkeypatch):
    monkeypatch.setattr(ed.techos_bajos, "alto_en", lambda *a: 3.6); e = _e(1.8, 2.1, dict(id=2, tipo="armario", nombre="armario", caja=dict(cx=1.0, cy=1.0, sx=1.0, sy=0.6, yaw=0.0, z0=0.0, z1=1.8))); ed.lamparas(T(), e); assert e["objetos"][0]["tipo"] == "lampara_pie"
