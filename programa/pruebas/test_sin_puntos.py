import os, sys, math, types, numpy as np, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sin_puntos as sp


def camara(C, mira):
    C, mira = np.array(C, float), np.array(mira, float); f = mira - C; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); R = np.stack([r, np.cross(f, r), f]); return types.SimpleNamespace(R=R, t=-R @ C, fx=500.0, fy=500.0, cx=320.0, cy=240.0, w=640, h=480)


def test_dos_mesas_de_cristal_por_sus_recuadros():
    cams = [camara((3 * math.cos(a), 3 * math.sin(a), 1.5), (0.2 * math.sin(3 * a), 0, .3)) for a in np.linspace(0, 4.5, 14)]; K = sp.Camaras(cams); r = np.random.default_rng(0); D, F = [], []
    reales = [np.array([.5, -.3, 1.0, .5, .32, 0]), np.array([-.9, .6, .42, .42, .5, 0])]
    for b in reales:
        R, den = K.ver(b)
        for j in range(len(cams)):
            if den[j] > .5 and r.random() < .7: D.append(R[j] + r.normal(0, .006, 4)); F.append(j)
    for j in (1, 5, 9): x, y = r.uniform(.1, .6, 2); D.append(np.array([x, y, x + .2, y + .25])); F.append(j)   # recuadros sueltos sin sentido
    S = sp.encajar(K, np.array(D), np.array(F), dict(x0=-2, x1=2, y0=-2, y1=2), sp.MEDIDAS["mesa"]); assert len(S) == 2
    for b in reales: s = min(S, key=lambda s: np.hypot(*(s["b"][:2] - b[:2]))); assert np.hypot(*(s["b"][:2] - b[:2])) < .1 and abs(s["b"][4] - b[4]) < .08


def test_no_se_pone_donde_ya_hay_un_mueble():
    o = dict(tipo="sofa", caja=dict(cx=0, cy=0, sx=2, sy=.9, yaw=0.0, z0=0, z1=.8)); assert sp.choca([0, 0, 1, .5, .4, 0], [o]) and not sp.choca([0, .8, 1, .5, .4, 0], [o])
