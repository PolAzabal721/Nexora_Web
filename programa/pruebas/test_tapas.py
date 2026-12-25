"""(25 dic) La forma y la foto de la tapa de una mesa. Se ven con siluetas y fotos hechas a mano."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import tapas

PX, MA = tapas.PX, tapas.MARGEN


def silueta(w, h, r=0.0, oval=False, giro=0.0, corrida=(0.0, 0.0)):
    H, W = int((h + 2 * MA) * PX), int((w + 2 * MA) * PX); Y, X = np.mgrid[:H, :W]; P = np.stack([X.ravel(), Y.ravel()], 1).astype(float)
    return (tapas._lejos(P, (W / 2 + corrida[0] * PX, H / 2 + corrida[1] * PX, w * PX, h * PX, giro), max(r * PX, 1.0), oval) < 0).reshape(H, W)


def test_esquinas_vivas_aunque_este_girada_y_le_tape_una_silla():
    M = silueta(1.6, 0.9, giro=0.045, corrida=(0.03, -0.02)); M[:130, :150] = False      # una silla metida en una esquina
    r = tapas.forma(M, np.ones(M.shape, bool), PX, 1.7, 0.95); assert r and r["que"] == "recta" and r["r"] == 0
    assert abs(r["ancho"] - 1.6) < 0.03 and abs(r["alto"] - 0.9) < 0.03 and abs(r["dx"] - 0.03) < 0.015 and abs(r["dy"] - 0.02) < 0.015 and abs(r["giro"] + 0.045) < 0.01


def test_esquinas_redondas_con_su_radio():
    for r0 in (0.12, 0.25, 0.42):
        M = silueta(1.5, 0.9, r0); r = tapas.forma(M, np.ones(M.shape, bool), PX, 1.55, 0.92); assert r and r["que"] == "redondeada" and abs(r["r"] - r0) < 0.03, (r0, r)


def test_redonda_por_un_lado_y_lo_demas_tapado():
    M = silueta(1.5, 1.0, 0.27); M[:, -int(0.45 * PX):] = False; M[int(0.5 * PX):int(0.7 * PX), -int(0.8 * PX):] = False
    r = tapas.forma(M, np.ones(M.shape, bool), PX, 1.5, 1.0); assert r is None or r["que"] != "ovalada"


def test_ovalada():
    M = silueta(1.6, 1.0, oval=True); r = tapas.forma(M, np.ones(M.shape, bool), PX, 1.62, 1.0); assert r and r["que"] == "ovalada"


def test_una_mancha_no_es_una_mesa():
    g = np.random.default_rng(2); from scipy import ndimage; M = ndimage.gaussian_filter(g.random((330, 520)), 14) > 0.5; assert tapas.forma(M, np.ones(M.shape, bool), PX, 1.5, 0.86) is None


def tablones(h, w, px):
    Y, X = np.mgrid[:h, :w]; g = np.random.default_rng(4); from scipy import ndimage
    v = ndimage.gaussian_filter(g.random((h, w)), (1.0, 14)); v = (v - v.mean()) / v.std() * 7; I = np.stack([150 + v, 96 + 0.8 * v, 55 + 0.6 * v], -1); I[np.abs(Y % int(0.18 * px) - 4) < 2] *= 0.45; return I


def test_se_quita_la_luz_y_no_el_color_del_tapete():
    h, w = 240, 420; Y, X = np.mgrid[:h, :w]; I = np.full((h, w, 3), (120.0, 80.0, 50.0)); te = (np.abs(X - w / 2) < 110) & (np.abs(Y - h / 2) < 70); I[te] = (200, 196, 188); L = I * np.exp(0.5 * (X / w - 0.5))[..., None]
    Z = tapas.sin_luz(np.clip(L, 0, 255).astype(np.uint8), np.ones((h, w), bool)); iz, de = Z[20:40, 10:60].mean(), Z[20:40, -60:-10].mean(); assert abs(iz / de - 1) < 0.10, (iz, de)
    assert Z[te].mean() / Z[~te].mean() > 0.9 * I[te].mean() / I[~te].mean()


def test_el_hueco_sigue_los_tablones():
    px = 420; h, w = int(0.8 * px), int(1.5 * px); I = tablones(h, w, px); J = I.copy(); H = np.zeros((h, w), bool); H[120:200, 260:350] = True; J[H] = (240, 240, 240); R = tapas.tapar(J, H, px); assert R is not None and R[H].max() < 225
    fila = lambda A: A[120:200, 270:340].mean((1, 2)); assert abs(int(np.argmin(fila(R))) - int(np.argmin(fila(I)))) <= 2      # la junta entre tablones pasa por el mismo sitio


def test_lisa_no_tiene_dibujo_y_los_tablones_si():
    px = 420; h, w = 300, 600; g = np.random.default_rng(1); liso = np.clip(200 + g.normal(0, 2, (h, w, 3)), 0, 255); M = np.ones((h, w), bool); assert tapas.dibujo(liso, M, px) < 0.03 and tapas.dibujo(tablones(h, w, px), M, px) > 0.06


def test_la_mesa_se_mide_por_su_silueta_solo_si_se_ve_bien():
    o = dict(caja=dict(cx=1.0, cy=2.0, sx=1.7, sy=1.0, yaw=0.0, z0=0, z1=0.75)); assert tapas.medir(o, dict(que="recta", r=0, ancho=1.6, alto=0.92, dx=0.03, dy=-0.02, giro=0.03, ajuste=0.8)) and o["caja"]["sx"] == 1.6 and abs(o["caja"]["cx"] - 1.03) < 1e-6
    o = dict(caja=dict(cx=1.0, cy=2.0, sx=1.7, sy=1.0, yaw=0.0, z0=0, z1=0.75)); assert not tapas.medir(o, dict(que="recta", r=0, ancho=1.6, alto=0.92, dx=0.03, dy=-0.02, giro=0.03, ajuste=0.6)) and not tapas.medir(o, dict(que="recta", r=0, ancho=0.9, alto=0.92, dx=0.03, dy=-0.02, giro=0.0, ajuste=0.9))


def test_varias_siluetas_y_una_se_sale():
    r = lambda q, a, x=0.0: dict(que=q, ajuste=a, r=x); R = [r("redondeada", 0.65, 0.278), r("redondeada", 0.72, 0.268), r("recta", 0.75), r("redondeada", 0.60, 0.55), r("redondeada", 0.66, 0.276)]; assert tapas.elegir(R) == 1
    assert tapas.elegir([r("recta", 0.6), r("recta", 0.77), r("redondeada", 0.55, 0.3), r("recta", 0.7)]) == 1 and tapas.elegir([r("ovalada", 0.7), r("ovalada", 0.8), r("recta", 0.6)]) == 1
