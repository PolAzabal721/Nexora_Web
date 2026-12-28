import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
import siluetas


class Cam:
    C = np.array([0.0, -2.0, 1.4]); gan = np.ones(3)


def corre(monkeypatch, M):
    im = np.zeros((*M.shape, 3), np.uint8) + np.uint8((40, 40, 40)); im[M] = (232, 220, 196); h, w = M.shape
    monkeypatch.setattr(siluetas, "con_margen", lambda c, x: (im, (4, 4, w - 4, h - 4))); monkeypatch.setattr(siluetas, "mascaras", lambda I, B: [M] * len(I)); monkeypatch.setattr(siluetas, "limpia", lambda M: M)
    q = dict(tipo="reloj", lado=30, _g=dict(X=np.array([0.0, 0.0, 1.3]), L=[dict(corte=False, an=60, al=70, foto=0, valor=1.0)])); siluetas.formas(None, [Cam()], [q]); return q


def test_el_de_la_repisa_es_una_caja_y_el_redondo_no(monkeypatch):
    y, x = np.mgrid[:80, :70]; q = corre(monkeypatch, (abs(x - 35) < 28) & (abs(y - 40) < 34)); assert q["forma"] == "sobremesa" and q["foto"].shape[0] > 60 and (q["foto"][:, :, 0] > 200).mean() > 0.95
    assert "forma" not in corre(monkeypatch, (x - 35) ** 2 + (y - 40) ** 2 < 30 ** 2)
