"""(25 dic) Lo que está de pie en el suelo: la papelera de debajo del escritorio"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import de_pie


class T:
    def log(self, m): pass


def _poner(monkeypatch, cosa, muebles):
    monkeypatch.setattr(de_pie, "fotos_del_borde", lambda *a, **k: [0, 1] if not k.get("menos") else []); f = np.zeros((40, 30, 3), np.uint8); monkeypatch.setattr(de_pie, "mirar", lambda c, d, B, H: [dict(dict(x=1.0, y=1.0, an=0.3, al=0.4, voto=0.6, color=[200, 200, 200], foto=f, lado=60, base=True, cortada=False, mira=0.0, maceta=None), **cosa)])
    esc = dict(medidas=dict(caja=dict(x0=0, x1=4, y0=0, y1=4), alto=2.5), objetos=muebles, paredes=[]); de_pie.poner(T(), esc, [None, None], None); return esc["_de_pie"]


def _mu(tipo, z1): return dict(id=0, tipo=tipo, caja=dict(cx=1.1, cy=1.0, sx=1.2, sy=0.7, yaw=0.0, z0=0.0, z1=z1))


def test_papelera_bajo_el_escritorio(monkeypatch):
    assert len(_poner(monkeypatch, dict(tipo="papelera"), [_mu("mesa", 0.75)])) == 1      # cabe y se le ve tocar el suelo


def test_dentro_de_una_comoda_no(monkeypatch):
    assert not _poner(monkeypatch, dict(tipo="papelera"), [_mu("mueble_bajo", 0.75)]); assert not _poner(monkeypatch, dict(tipo="papelera", base=False), [_mu("mesa", 0.75)]); assert not _poner(monkeypatch, dict(tipo="papelera", al=0.72), [_mu("mesa", 0.75)])


def test_una_lampara_baja_junto_a_la_cama_va_en_su_mesilla():
    import etapa_detalle as ed
    cama = dict(id=0, tipo="cama", color=[160, 110, 70], cama=dict(color_base=[120, 80, 45]), caja=dict(cx=2.0, cy=1.0, sx=2.0, sy=0.95, yaw=0.0, z0=0.0, z1=0.6)); una = dict(id=1, tipo="lampara_pie", nombre="lámpara de pie", desde_fotos=True, base_tapada=True, base=0.0, caja=dict(cx=1.1, cy=1.75, sx=0.26, sy=0.26, yaw=0.0, z0=0.0, z1=1.12)); otra = dict(id=2, tipo="lampara_pie", base=0.68, caja=dict(cx=1.1, cy=4.0, sx=0.3, sy=0.3, yaw=0.0, z0=0.68, z1=1.1))
    esc = dict(objetos=[cama, una, otra]); assert ed.mesillas_que_faltan(T(), esc) == 1 and abs(una["base"] - 0.68) < 1e-6 and [o["tipo"] for o in esc["objetos"]].count("mesita") == 1
    alta = dict(una, id=3, base=0.0, caja=dict(una["caja"], z0=0.0, z1=1.6)); esc = dict(objetos=[cama, alta]); assert ed.mesillas_que_faltan(T(), esc) == 0      # una de metro sesenta sí es de pie
    vista = dict(una, id=3, base=0.0, base_tapada=False, caja=dict(una["caja"], z0=0.0)); esc = dict(objetos=[cama, vista]); assert ed.mesillas_que_faltan(T(), esc) == 0      # y si se le ve la base en el suelo, también
