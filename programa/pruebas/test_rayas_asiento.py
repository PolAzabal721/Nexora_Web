import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import rayas_asiento as ra


def tela(h=150, w=150, px=300, paso=0.20, giro=0.0, de_lado=False, lisa=False, semilla=0):
    r = np.random.default_rng(semilla); Y, X = np.mgrid[:h, :w] / px; t = np.deg2rad(giro); s = (X * np.cos(t) + Y * np.sin(t)) if not de_lado else (Y * np.cos(t) - X * np.sin(t)); f = (s % paso) / paso; C = np.array([[50, 45, 52], [120, 95, 80], [230, 218, 200], [160, 135, 115], [235, 225, 210], [110, 88, 74]], float)
    I = C[(f * 6).astype(int) % 6] if not lisa else np.zeros((h, w, 3)) + [90, 75, 70]; luz = 1 + 0.5 * (Y / Y.max() - 0.5) + 0.2 * (X / X.max() - 0.5); I = I * luz[..., None] * (1 + 0.05 * ndimage.gaussian_filter(r.normal(0, 1, (h, w)), 3)[..., None] * 3)
    if lisa: I[:, w // 2 - 1:w // 2 + 2] *= 0.35                              # la costura entre dos cojines
    return np.clip(I, 0, 255).astype(np.uint8), np.ones((h, w), bool)


def test_rayas_derechas_y_torcidas():
    for giro in (0, 9): q = ra.perfil(*tela(giro=giro), 300); assert ra.son_rayas(q) and q["eje"] == 0 and abs(q["giro"] - giro) <= 5, (giro, q["giro"], q["orden"])
    q = ra.perfil(*tela(de_lado=True), 300); assert ra.son_rayas(q) and q["eje"] == 1


def test_un_cojin_liso_con_su_costura_no_son_rayas():
    assert not ra.son_rayas(ra.perfil(*tela(lisa=True), 300))


def test_se_teje_una_vuelta_entera():
    q = ra.perfil(*tela(w=170), 300); G, an, al, c = ra.tejer(q["p"], 300); assert abs(an - 0.20) < 0.015 and G.shape[0] == round(al * 500)
    f = G.mean((0, 2)); assert f.max() > 185 and f.min() < 75                   # las claras, claras; y las oscuras, oscuras
    assert abs(float(f[0]) - float(f[-1])) < 60                                 # el final empalma con el principio
