import sys, os, types
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
import adornos_pared as ap


class T:
    def __init__(self, d): self.d = d; self.l = []
    def log(self, m): self.l.append(m)
    def ruta(self, *a): os.makedirs(os.path.join(self.d, *a[:-1]), exist_ok=True); return os.path.join(self.d, *a)


def pared(L=4.0, H=2.4, px=160):
    """una pared crema con un abanico amarillo (medio disco) de 1,5 m en u 1,2-2,7 y z 1,0-1,75"""
    I = np.zeros((int(H * px), int(L * px), 3), np.uint8) + np.array([225, 210, 190], np.uint8); Y, X = np.mgrid[:I.shape[0], :I.shape[1]]; u, z = X / px, H - Y / px; M = ((u - 1.95) ** 2 + (z - 1.0) ** 2 < 0.75 ** 2) & (z > 1.0); I[M] = (225, 190, 40); return I, M


def test_el_abanico_se_recorta_y_se_cuelga(tmp_path):
    I, M = pared(); t = T(str(tmp_path)); esc = dict(paredes=[dict(nombre="p", a=[0, 0], b=[4, 0], color_liso=[225, 210, 190])]); H, L, px = 2.4, 4.0, 160

    def recortar(n, u0, u1, z0, z1, p):
        f = lambda A, m: np.asarray(Image.fromarray(A).crop((int(u0 * px), int((H - z1) * px), int(u1 * px), int((H - z0) * px))).resize((int((u1 - u0) * p), int((z1 - z0) * p)), m)); recortar.M = f((M * 255).astype(np.uint8), Image.NEAREST) > 127; return f(I, Image.BILINEAR), np.ones(recortar.M.shape, bool)
    det = lambda im, tx: [("hand fan", 0.6, 1.2 / L, 2.7 / L, 1.0 / H, 1.75 / H), ("wall art", 0.5, 1.22 / L, 2.69 / L, 1.0 / H, 1.74 / H), ("wreath", 0.6, 3.0 / L, 3.5 / L, 1.2 / H, 1.7 / H)]
    n = ap.poner(t, esc, {"p": (I, np.ones(I.shape[:2], bool), px)}, {"p": [(2.9, 3.6, 0.9, 1.9)]}, recortar, det, mascara=lambda im, c: recortar.M, notas=lambda i: dict(adorno=0.98, cuadro=0.01, nada=0.01, otra=0.0)); assert n == 1      # el de la derecha está detrás de un mueble
    q = esc["paredes"][0]["adornos"][0]; assert abs(q["u0"] - 1.2) < 0.02 and abs(q["u1"] - 2.7) < 0.02 and abs(q["z1"] - 1.75) < 0.02; A = np.asarray(Image.open(t.ruta("texturas", q["img"]))); assert A.shape[2] == 4 and A[2, 2, 3] == 0 and A[-10, A.shape[1] // 2, 3] == 255


def test_un_rectangulo_no_es_un_adorno():
    M = np.zeros((200, 200), bool); M[40:160, 30:170] = True; assert ap.silueta_buena(M) is None
    Y, X = np.mgrid[:200, :200]; assert ap.silueta_buena((X - 100) ** 2 + (Y - 100) ** 2 < 70 ** 2) is not None      # un plato sí


def test_si_no_lo_parece_no_se_cuelga(tmp_path):
    I, M = pared(); esc = dict(paredes=[dict(nombre="p", a=[0, 0], b=[4, 0])]); det = lambda im, tx: [("wall art", 0.7, 0.3, 0.6, 0.45, 0.7)]
    n = ap.poner(T(str(tmp_path)), esc, {"p": (I, np.ones(I.shape[:2], bool), 160)}, {}, lambda *a: (np.zeros((200, 200, 3), np.uint8), np.ones((200, 200), bool)), det, mascara=lambda im, c: np.ones(im.shape[:2], bool), notas=lambda i: dict(adorno=0.2, cuadro=0.7, nada=0.05, otra=0.05)); assert n == 0 and "adornos" not in esc["paredes"][0]


def test_la_silueta_como_dibujo_de_lineas():
    y, x = np.mgrid[:200, :300]; r = np.hypot(x - 150, y - 100); C = ap.contornos((r < 90) & (r > 45)); assert sorted(c["hueco"] for c in C) == [False, True]      # una corona: el de fuera y su agujero
    p = np.array(next(c["p"] for c in C if not c["hueco"])); assert abs(p[:, 0].min() - 0.2) < 0.02 and abs(p[:, 1].max() - 0.95) < 0.02 and 12 < len(p) < 140
    assert ap.contornos(np.zeros((50, 50), bool)) is None
