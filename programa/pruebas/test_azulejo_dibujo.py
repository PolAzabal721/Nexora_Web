"""(25 dic) Paredes de azulejo pieza a pieza: juntas, cenefa, colores, orden y montaje."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy import ndimage
import azulejo_dibujo as ad

PX, H = 200, 2.5
BL, VE = np.array([236, 234, 226.0]), np.array([210, 214, 160.0])


def pared(L, f, orden, al=0.25, an=0.20, zc=1.20, hc=0.06, sh=0.0, luz=(1.0, 0.0, 0.0), sem=0, junta=(110, 112, 96), jw=0.004, dz=0.0):
    """una pared de mentira: columnas de dos colores (orden), una cenefa con manchas, juntas y una luz que cambia → foto"""
    r = np.random.default_rng(sem); W, h = int(L * PX), int(H * PX); x, z = np.meshgrid((np.arange(W) + 0.5) / PX, H - (np.arange(h) + 0.5) / PX); z = z - dz
    en = (z >= zc) & (z < zc + hc) if hc else np.zeros(z.shape, bool); t = np.where(z < zc, z - zc, z - zc - hc); fila = np.floor(t / al).astype(int); u = x - f - (fila % 2) * sh * an; c = np.floor(u / an).astype(int); k = np.array(orden)[c % len(orden)]; I = np.where(k[..., None] == 0, BL, VE)
    g = ndimage.gaussian_filter(np.random.default_rng(99).normal(0, 1, (int(hc * PX) + 2, int(an * PX))), 2, mode="wrap") if hc else None
    if hc: yy, xx = np.clip(((z - zc) * PX).astype(int), 0, g.shape[0] - 1), ((x - f) * PX).astype(int) % g.shape[1]; I = np.where(en[..., None], np.where((g[yy, xx] > 0.05)[..., None], (60, 80, 50), (235, 235, 230)), I)
    cu = lambda d: np.clip(jw * PX / 2 + 0.5 - np.abs(d) * PX, 0, 1); j = np.maximum(cu(u - np.round(u / an) * an), np.where(en, 0, cu(t - np.round(t / al) * al)))      # la junta, con su grueso repartido entre puntos
    if hc: j = np.maximum(j, np.maximum(cu(z - zc), cu(z - zc - hc)))
    I = I * (1 - j[..., None]) + np.array(junta, float) * j[..., None]; I = np.stack([ndimage.gaussian_filter(I[..., q], 0.5) for q in range(3)], -1)
    return np.clip(I * (luz[0] + luz[1] * (x / L - 0.5) + luz[2] * (z / H - 0.5))[..., None] + r.normal(0, 1.5, I.shape), 0, 255).astype(np.uint8)


def bano():
    A = pared(2.0, 0.07, [1, 0, 0], luz=(0.85, 0.2, 0.15), sem=1); B = pared(1.6, 0.13, [1, 0, 0], luz=(0.7, -0.1, 0.25), sem=2, dz=0.015); MA, MB = np.ones(A.shape[:2], bool), np.ones(B.shape[:2], bool)
    A[int(1.1 * PX):int(1.9 * PX), int(0.7 * PX):int(1.0 * PX)] = (120, 90, 70); MB[int(1.0 * PX):, int(0.9 * PX):] = False; MA[:, int(1.7 * PX):] = False; return {"a": (A, MA), "b": (B, MB)}      # una toalla, un mueble y un trozo que nadie vio


def test_juntas_y_cenefa():
    R = ad.rejilla(bano(), PX, H); assert abs(R["an"] - 0.20) < 0.005 and abs(R["al"] - 0.25) < 0.006 and abs(R["hc"] - 0.06) < 0.014 and abs(R["z"] - 1.20) < 0.02 and R["sh"] == 0 and R["claras"] == 0


def test_colores_orden_y_lo_que_no_se_ve():
    PA = bano(); R = ad.rejilla(PA, PX, H); L, B, CO, CU = ad.piezas(PA, R, PX, H); C = ad.clases(L); assert len(C) == 2
    T, ac, modo = ad.reparto(L, CO, len(B), C); assert ac > 0.9; bien = mal = 0
    for n, f in (("a", 0.07), ("b", 0.13)):
        for c, x in enumerate(CO[n]):
            for r, (z0, z1, ce) in enumerate(B):
                if ce or x < -0.21 or x > 2.0: continue
                v = [1, 0, 0][int(round((x - f) / 0.20)) % 3]; bien += T[n][r, c] == v; mal += T[n][r, c] != v
    assert bien > 12 * mal


def test_montar():
    PA = bano(); R = ad.rejilla(PA, PX, H); L, B, CO, CU = ad.piezas(PA, R, PX, H); C = ad.clases(L); T, _, _ = ad.reparto(L, CO, len(B), C); C2 = ad.al_blanco(L, C); bib, cen = ad.biblioteca(L, C); ju = ad.junta(L, R, PX); assert all(bib) and cen and 0.0015 <= ju[0] <= 0.006 and ju[1].min() > 0.2
    f = float(np.median([x - c * R["an"] for c, x in enumerate(CO["a"])])); O, m = ad.montar(T["a"], R, B, [[q * np.exp(C2[k] - C[k]) for q in v] for k, v in enumerate(bib)], cen, {}, C2, ju, 2.0, H, f, px=200); y, x = int((H - 0.85) * 200), int(0.80 * 200)
    assert np.abs(O[y - 8:y + 8, x - 8:x + 8].mean((0, 1)) - [210, 214, 160]).max() < 30 or np.abs(O[y - 8:y + 8, x - 8:x + 8].mean((0, 1)) - [236, 234, 226]).max() < 16      # donde estaba la toalla hay azulejo
    assert O[y - 8:y + 8, x - 8:x + 8].std((0, 1)).max() < 12 and 0.01 < (m > 0.5).mean() < 0.12


def test_a_rompejuntas():
    A = pared(2.4, 0.10, [0], an=0.36, al=0.225, hc=0, zc=1.125, sh=0.5, junta=(250, 250, 248), luz=(0.62, 0.1, 0.1)); B = pared(1.9, 0.21, [0], an=0.36, al=0.225, hc=0, zc=1.125, sh=0.5, junta=(250, 250, 248), luz=(0.55, 0.05, 0.1), sem=4); U = lambda q: (q, np.ones(q.shape[:2], bool)); R = ad.rejilla({"a": U(A), "b": U(B)}, PX, H)
    assert R["sh"] == 0.5 and abs(R["an"] - 0.36) < 0.008 and abs(R["al"] - 0.225) < 0.006 and R["claras"] == 1


def test_ni_pintura_ni_tablas():
    r = np.random.default_rng(3); yy, xx = np.mgrid[0:int(H * PX), 0:int(2.2 * PX)]; P = np.clip(205 + 14 * (yy / yy.max() - 0.5)[..., None] + r.normal(0, 2.5, (*yy.shape, 3)), 0, 255).astype(np.uint8); F = P.copy(); F[:, (xx[0] % int(0.12 * PX)) < 1] = 120; U = lambda q: (q, np.ones(q.shape[:2], bool)); assert ad.rejilla({"a": U(P), "b": U(P[:, ::-1])}, PX, H) is None and ad.rejilla({"a": U(F), "b": U(F[:, ::-1])}, PX, H) is None      # pintura; y un friso de tablas de pie


def test_una_pared_a_oscuras_no_cambia_de_color():
    PA = bano(); O = pared(1.8, 0.05, [1], luz=(0.45, 0.05, 0.1), sem=7); PA["c"] = (O, np.ones(O.shape[:2], bool)); R = ad.rejilla(PA, PX, H); L, B, CO, CU = ad.piezas(PA, R, PX, H); C = ad.clases(L); k = [p["k"] for p in L if p["n"] == "c" and not p["cen"]]; assert len(C) == 2 and np.mean(np.array(k) == 1) > 0.9      # toda verde: no son blancas con poca luz


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("bien", k)
