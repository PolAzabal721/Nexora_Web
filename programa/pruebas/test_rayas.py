# (25 dic) Paredes a rayas: se encuentran con su ancho, su color y sus alturas; una pared lisa, con ruido o con papel de dibujo no lo es.
import os, sys
import numpy as np, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rayas


def pared(L=3.2, H=2.6, p=100, cada=.19, neg=.5, z0=0.0, z1=2.1, ca=(25, 25, 28), cb=(225, 215, 200), fondo=(215, 210, 200), ruido=6, semilla=1):
    from scipy import ndimage
    rng = np.random.default_rng(semilla); h, w = int(H * p), int(L * p); yy, xx = np.mgrid[0:h, 0:w]; u, z = xx / p, (h - yy) / p; A = np.where((((u + .03) % cada) / cada < neg)[..., None], ca, cb).astype(float); A = np.where(((z >= z0) & (z <= z1))[..., None], A, fondo)
    A = A * (.6 + .5 * np.exp(-((u - 1.0) ** 2 + (z - 1.8) ** 2) / .9))[..., None]; A = np.stack([ndimage.gaussian_filter(A[..., k], 1.0) for k in range(3)], -1) + rng.normal(0, ruido, A.shape); li = np.ones((h, w), bool); li[h - int(.9 * p):, int(.5 * p):int(2 * p)] = False
    return np.clip(A, 0, 255).astype(np.uint8), li, p


@pytest.mark.parametrize("kw", [dict(), dict(cada=.42), dict(neg=.25), dict(z0=.95, z1=2.6), dict(cada=.06, ca=(110, 130, 175))])
def test_encuentra_las_rayas(kw):
    r = rayas.buscar(*pared(**kw)); assert r is not None
    assert abs(r["cada"] - kw.get("cada", .19)) < 0.012 * max(1, kw.get("cada", .19) / .1); assert abs(r["z0"] - kw.get("z0", 0)) < .12 and abs(r["z1"] - kw.get("z1", 2.1)) < .12
    assert len(r["rayas"]) == 2; os_ = min(r["rayas"], key=lambda q: sum(q[2])); assert abs((os_[1] - os_[0]) - kw.get("neg", .5)) < 0.12


def test_lo_que_no_son_rayas():
    assert rayas.buscar(*pared(ca=(220, 215, 205), cb=(220, 215, 205))) is None      # lisa
    im, li, p = pared(ca=(220, 215, 205), cb=(220, 215, 205)); rng = np.random.default_rng(3); im = im.copy()
    for _ in range(60): x, y = rng.integers(0, im.shape[1] - 20), rng.integers(0, im.shape[0] - 20); im[y:y + 18, x:x + 15] = rng.integers(20, 230, 3)      # con dibujo suelto
    assert rayas.buscar(im, li, p) is None
    im, li, p = pared(ca=(220, 215, 205), cb=(220, 215, 205)); im = im.copy(); im[:, 100:140] = 40; im[:, 200:215] = 60; assert rayas.buscar(im, li, p) is None      # dos cosas altas no son rayas


def test_la_pieza_y_el_reparto(tmp_path):
    im, li, p = pared(); r = rayas.buscar(im, li, p); z = rayas.pieza(r); assert z.shape[2] == 3 and z.shape[1] == round(r["cada"] * 500); v = z.reshape(-1, 3).mean(1); assert ((v < 60) | (v > 140)).mean() > 0.95      # el canto, limpio

    class T:
        def ruta(self, *a): os.makedirs(tmp_path / "texturas", exist_ok=True); return str(tmp_path.joinpath(*a))
        def log(self, m): pass
    esc = dict(medidas=dict(alto=2.6), paredes=[dict(nombre="pared_n", a=[0, 0], b=[3.2, 0]), dict(nombre="pared_s", a=[0, 3], b=[3.2, 3])]); lisa = pared(ca=(220, 215, 205), cb=(220, 215, 205))
    n = rayas.poner(T(), esc, {"pared_n": (im, li, p), "pared_s": lisa}, notas=lambda L: np.tile([[.9, .02, .02, .02, .02, .02]], (len(L), 1))); assert n == 1
    q = esc["paredes"][0]["papel"]; assert abs(q["ancho"] - .19) < .01 and abs(q["z1"] - 2.1) < .1 and os.path.exists(tmp_path / "texturas" / q["img"]); assert min(esc["paredes"][0]["color_liso"]) > 120 and "papel" not in esc["paredes"][1]
    esc = dict(medidas=dict(alto=2.6), paredes=[dict(nombre="pared_n", a=[0, 0], b=[3.2, 0])]); assert rayas.poner(T(), esc, {"pared_n": (im, li, p)}, notas=lambda L: np.tile([[.1, .7, .1, .05, .03, .02]], (len(L), 1))) == 0      # si de cerca es una cortina, no


def test_las_rayas_caen_en_su_sitio(tmp_path):
    class T:
        def ruta(self, *a): os.makedirs(tmp_path / "texturas", exist_ok=True); return str(tmp_path.joinpath(*a))
        def log(self, m): pass
    from PIL import Image
    a, b = pared(), pared(semilla=2); b = (np.roll(b[0], 7, 1), b[1], b[2]); esc = dict(medidas=dict(alto=2.6), paredes=[dict(nombre="n", a=[0, 0], b=[3.2, 0]), dict(nombre="s", a=[0, 3], b=[3.2, 3])]); assert rayas.poner(T(), esc, dict(n=a, s=b), notas=lambda L: np.tile([[.9, .02, .02, .02, .02, .02]], (len(L), 1))) == 2
    for w, (im, li, p) in zip(esc["paredes"], (a, b)):                        # lo que se dibujará en cada punto de la pared, frente a lo que hay
        q = w["papel"]; z = np.asarray(Image.open(tmp_path / "texturas" / q["img"]).convert("L")).astype(float)[0]; x = (np.arange(im.shape[1]) + .5) / p; d = z[(((x - q["fu"]) / q["ancho"]) % 1 * len(z)).astype(int)]; v = im[80:110].astype(float).mean((0, 2)); assert np.corrcoef(d, v)[0, 1] > 0.75, w["nombre"]
