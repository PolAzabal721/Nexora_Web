# umbral aparte de «visto y no detectado» para las mesas (visto_frac_mesa)
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import CFG, Trabajo
import etapa_objetos as eo


class Camara:
    def libre(self): pass


def quedan(monkeypatch, **cfg):
    monkeypatch.setattr(eo.g, "visibles", lambda c, P: (np.ones(len(P), bool), None))
    for k, v in {"visto_frac": 0.8, "visto_min": 4, **cfg}.items(): monkeypatch.setitem(CFG, k, v)
    objs = [dict(tipo=t, idx=list(range(20)), detecciones=5) for t in ("mesa", "armario")]   # 5 detecciones / 10 fotos
    t = type("T", (), {"log": lambda self, m: None})()
    return [o["tipo"] for o in eo.visto_y_no_detectado(t, objs, np.zeros((20, 3)), [Camara() for _ in range(10)])]


def test_por_defecto_las_mesas_usan_un_umbral_mas_bajo(monkeypatch):
    monkeypatch.delitem(CFG, "visto_frac_mesa", raising=False)
    assert quedan(monkeypatch) == []                 # 5 de 10 fotos = 0,5: menos de 0,6 y de 0,8
    assert quedan(monkeypatch, visto_frac=0.5) == ["mesa", "armario"]


def test_umbral_solo_para_mesas(monkeypatch):
    assert quedan(monkeypatch, visto_frac_mesa=0.45) == ["mesa"]
