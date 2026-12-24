import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import techos, aguas, geometria as g

B = dict(x0=0.0, x1=5.0, y0=0.0, y1=4.0)


def _mirada(n, c, p, an=0.5, al=0.4, voto=0.5, z=None, corta=0, ruido=0.0, r=np.random.default_rng(0)):
    c, p = np.array(c, float), np.array(p, float); d = p - c; t = np.linalg.norm(d); d = d / t + r.normal(0, ruido, 3); return dict(n=n, c=c, d=d / np.linalg.norm(d), an=an / t, al=al / t, voto=voto, et="chandelier", corta=corta, z=t if z is None else z, foto=None, area=100.0)


def test_una_arana_vista_en_varias_fotos():
    p = (2.6, 1.7, 2.1); L = [_mirada(i, c, p, ruido=0.012) for i, c in enumerate([(0.5, 0.5, 1.5), (4.4, 0.6, 1.4), (1.0, 3.5, 1.6), (4.0, 3.4, 1.5)])]; R = techos.cruzar(L, B, 2.6)
    assert len(R) == 1 and np.linalg.norm(R[0][0] - p) < 0.12 and len(R[0][1]) == 4, R


def test_dos_lamparas_no_se_mezclan():
    P = [(1.2, 1.2, 2.2), (3.8, 2.9, 2.2)]; C = [(0.4, 3.5, 1.5), (4.6, 0.5, 1.5), (2.5, 0.4, 1.4)]; L = [_mirada(i, c, p, ruido=0.008) for i, c in enumerate(C) for p in P]; R = sorted(techos.cruzar(L, B, 2.6), key=lambda q: q[0][0])
    assert len(R) == 2 and all(np.linalg.norm(r[0] - p) < 0.15 for r, p in zip(R, P)), R


def test_una_sola_foto_solo_vale_pegada_al_techo():
    ok = _mirada(0, (1.0, 1.0, 1.5), (2.5, 2.0, 2.55), voto=0.7); lejos = _mirada(0, (1.0, 1.0, 1.5), (2.5, 2.0, 2.55), voto=0.7, z=0.9)
    assert len(techos.cruzar([ok], B, 2.6)) == 1 and not techos.cruzar([lejos], B, 2.6) and not techos.cruzar([dict(ok, voto=0.4)], B, 2.6)


def test_una_lampara_de_pie_no_cuelga_del_techo():
    p = (2.0, 2.0, 1.1); L = [_mirada(i, c, p) for i, c in enumerate([(0.5, 0.5, 1.5), (4.4, 0.6, 1.4), (1.0, 3.5, 1.6)])]
    assert not techos.cruzar(L, B, 2.6)


def _manchas(h, w, f, semilla=1):
    from scipy import ndimage
    z = ndimage.gaussian_filter(np.random.default_rng(semilla).normal(size=(h, w)), 7); return f * z / z.std()


def test_aguas_solo_si_se_marcan():
    im = lambda f: np.clip(130 * np.exp(_manchas(320, 480, f))[..., None] * np.ones(3), 0, 255).astype(np.uint8); li = np.ones((320, 480), bool)
    assert aguas.marcado(*aguas.resto(im(0.05), li, 160), 160)[0] > 0.028 > aguas.marcado(*aguas.resto(im(0.006), li, 160), 160)[0]


def test_aguas_costuras_no_se_repiten():
    li = np.ones((320, 480), bool); a, b = _manchas(320, 480, .05, 1), _manchas(320, 480, .05, 2)
    assert aguas.se_repite(a, li, np.roll(a, 3, 1), li, 160) > 0.8 and aguas.se_repite(a, li, b, li, 160) < 0.35


def test_trozo_repetible_sin_junta():
    a = aguas.repetible(_manchas(300, 300, .05)); assert a.shape[0] == a.shape[1]
    j = max(np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0] - a[-1]).mean()); assert j < 3.0 * np.abs(np.diff(a, axis=1)).mean()


def test_rellenar_no_deja_negro():
    for q in ((585, 164), (400, 1300), (97, 640)):
        a = np.full((*q, 3), np.nan, np.float32); a[-20:, -20:] = (90, 120, 150); f = g.rellenar(a); assert np.abs(f - (90, 120, 150)).max() < 1
