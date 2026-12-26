import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import baldosa_real as br


def suelo(lado=0.30, px=240, W=2.4, H=2.1, semilla=0, signo=-1):
    """baldosas de barro, cada una de su tono, con la junta clara u oscura y la luz de una ventana"""
    r = np.random.default_rng(semilla); h, w = int(H * px), int(W * px); d = int(lado * px); ny, nx = h // d + 1, w // d + 1; I = np.zeros((h, w, 3)); tn = r.normal(0, 0.10, (ny, nx)); g_ = ndimage.gaussian_filter(r.normal(0, 1, (h, w)), 2.2); g_ /= g_.std()
    for j in range(ny):
        for i in range(nx): I[j * d:(j + 1) * d, i * d:(i + 1) * d] = np.array([150, 85, 55]) * np.exp(tn[j, i])
    I *= np.exp(0.05 * g_)[..., None]; Y, X = np.mgrid[:h, :w]; m = (X % d < 2) | (Y % d < 2); I[m] = (70, 45, 35) if signo < 0 else (215, 190, 160); I *= (0.7 + 0.6 * X / w)[..., None]; return np.clip(I, 0, 255).astype(np.uint8), np.ones((h, w), bool)


def test_se_recortan_por_su_junta_y_sin_la_luz():
    for signo in (-1, 1):
        I, li = suelo(signo=signo); q = br.piezas(I, li, 240, dict(ancho=0.30, alto=0.30, giro=0.0, signo=signo, grueso=0.004)); assert q and len(q[0]) >= 15, signo
        for p, _ in q[0]: a = p.mean(-1); assert a[2:-2, 2:-2].std() < 0.13 and abs(np.log(a[:, :8].mean() / a[:, -8:].mean())) < 0.08      # ni junta por dentro ni la luz de la ventana


def test_el_suelo_montado_se_repite_y_no_lleva_dos_iguales_juntas():
    I, li = suelo(); P, c, _ = br.piezas(I, li, 240, dict(ancho=0.30, alto=0.30, giro=0.0, signo=-1, grueso=0.004)); A, wa, ha = br.pintar([p for p, _ in P], (150, 85, 55), (70, 45, 35), 0.30, 0.30, 0.005); assert abs(wa - 2.4) < 0.02 and A.shape[1] == round(wa * br.PX)
    assert np.abs(A.reshape(-1, 3).mean(0) - [150, 85, 55]).max() < 22; l = A.astype(float).mean(2); j = np.r_[l[:, :1].mean(), l[:1].mean()]; assert j.max() < 0.75 * l.mean()      # la junta, en el borde


def test_guardar_y_leer(tmp_path):
    P = [(np.full((40, 50, 3), 1.0, np.float32), 1.0), (np.full((40, 50, 3), 0.8, np.float32), 1.0)]; f = str(tmp_path / "p.png"); br.guardar(P, f); L = br.leer(f, 2); assert len(L) == 2 and abs(L[1].mean() - 0.8) < 0.01


def test_lo_mate_y_lo_pulido():
    assert br.aspereza([1], dict(mate=0.9, satinado=0.1, brillo=0.0)) > 0.55 and br.aspereza([1], dict(mate=0.0, satinado=0.1, brillo=0.9)) < 0.2
