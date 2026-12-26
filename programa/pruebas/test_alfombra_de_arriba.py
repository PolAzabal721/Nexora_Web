import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from scipy import ndimage
import alfombras as al


def persa(h=360, w=240, semilla=0):
    """simétrica respecto a su centro, con cenefa: un cuarto al azar y sus espejos"""
    r = np.random.default_rng(semilla); q = ndimage.gaussian_filter(r.normal(0, 1, (h // 2, w // 2, 3)), (5, 5, 0)); q = q / q.std() * 38 + [130, 60, 50]; q[:36] = q[:36] * 0.3 + [170, 130, 70]; q[:, :36] = q[:, :36] * 0.3 + [170, 130, 70]
    A = np.concatenate([q, q[:, ::-1]], 1); return np.clip(np.concatenate([A, A[::-1]], 0), 0, 255).astype(np.uint8)


def test_lo_tapado_se_copia_de_su_simetrico():
    I = persa(); ok = np.ones(I.shape[:2], bool); ok[60:170, 20:110] = False; T = I.copy(); T[~ok] = 90; R, o2 = al.completar_dibujo(T, ok, 200); assert o2.mean() > 0.97
    e = np.abs(R[~ok].astype(float) - I[~ok]).mean(); assert e < 14, e


def test_la_cenefa_no_se_copia_en_medio():
    I = persa(semilla=3); ok = np.ones(I.shape[:2], bool); ok[130:230, 60:180] = False; T = I.copy(); T[~ok] = 90; R, _ = al.completar_dibujo(T, ok, 200); R = al.por_reflejo(R, _, 200)
    c = R[~ok].astype(float); assert (np.abs(c - [170, 130, 70]).max(1) < 25).mean() < 0.12      # el color de la cenefa


def test_lo_que_quema_el_sol_no_cuenta_salvo_que_sea_blanca():
    I = persa(); ok = np.ones(I.shape[:2], bool); J = I.copy(); J[100:220, 40:200] = 255; q = al.quemado(J, ok, 200); assert q[110:210, 50:190].all() and q.mean() < 0.35
    B = np.full((200, 200, 3), 250, np.uint8); assert not al.quemado(B, np.ones((200, 200), bool), 200).any()


def test_rayas_en_el_pelo_y_pelo_liso():
    r = np.random.default_rng(1); h, w = 300, 300; Y, X = np.mgrid[:h, :w]; g_ = ndimage.gaussian_filter(r.normal(0, 1, (h, w)), 2); g_ = g_ / g_.std() * 0.12; ra = np.abs((X + 0.4 * Y) % 130 - 30) < 12
    A = np.where(ra[..., None], (215, 205, 200), (90, 65, 60)) * (1 + g_)[..., None]; B = np.array([90, 65, 60]) * (1 + g_)[..., None]; q, c = al.dibujo_de_pelo(np.clip(A, 0, 255), 200); assert q is not None and q.shape == (h, w, 3) and c > 0.8
    q, c = al.dibujo_de_pelo(np.clip(B, 0, 255), 200); assert q is None and c < 0.35
    A[:, -9:] = (30, 34, 38); q, c = al.dibujo_de_pelo(np.clip(A, 0, 255), 200); assert q[:, -5:].mean() > 60      # el canto era del hogar de la chimenea


def test_que_es_por_la_foto_enderezada():
    n = lambda **k: {**dict.fromkeys(al.DE_ARRIBA, 0.02), **k}
    assert al.segun_arriba("lisa", n(dibujo=0.56, persa=0.25, lisa=0.12), 0.88) == "dibujo"      # el kilim con la mesa encima
    assert al.segun_arriba("lisa", n(suelo=0.77, lisa=0.12), 0.68) == "suelo"                    # una losa de pizarra
    assert al.segun_arriba("peluda", n(dibujo=0.81, peluda=0.10, lisa=0.07), 1.22) == "peluda con dibujo"
    assert al.segun_arriba("peluda", n(lisa=0.74, peluda=0.17), 0.93) == "peluda"                # la roja, con las patas de la silla
    assert al.segun_arriba("oveja", n(suelo=0.40, cosas=0.27, plastico=0.26), 0.85) == "dibujo"  # una alfombrilla de plástico con confeti
    assert al.segun_arriba("persa", n(persa=0.42, lisa=0.30), 1.22) == "persa" and al.segun_arriba("lisa", n(lisa=0.95), 0.04) == "lisa"


def test_un_cuadro_suelto_no_es_una_mancha():
    m = np.zeros((450, 300), bool); m[60:90, 100:130] = m[120:150, 130:160] = m[200:230, 40:70] = True      # cuadros de 10 cm a 300 puntos por metro
    assert not al.manchas(m, 300).any()
    m[300:400, 150:260] = True; q = al.manchas(m, 300); assert q[310:390, 160:250].all() and not q[60:90, 100:130].any() and not q[:250].any()


def test_de_pelo_y_con_rayas():
    n = lambda **k: {**{q: 0.0 for q in al.DE_ARRIBA}, **k}
    assert al.segun_arriba("peluda", n(dibujo=0.55, peluda=0.26, lisa=0.15), 1.14) == "peluda con dibujo"
    assert al.segun_arriba("peluda", n(dibujo=0.20, lisa=0.59, peluda=0.06), 0.74) == "peluda" and al.segun_arriba("peluda", n(cosas=0.85, dibujo=0.03, lisa=0.07), 1.10) == "peluda"
