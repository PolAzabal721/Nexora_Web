"""(25 dic) El color de una cortina es el de su tela (no el de la ventana ni el de la pared que asoman) y, si tiene dibujo, se copia."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cortinas

PX = 200


def tela(color, rayas=0.0, h=400, w=90):
    r = np.random.default_rng(0); im = np.tile(np.array(color, float), (h, w, 1)); im *= (1 + .3 * np.sin(np.arange(w) / 2.6))[None, :, None]
    if rayas: im *= (1 - rayas * ((np.arange(h) // 20) % 3 == 0))[:, None, None]
    return np.clip(im + r.normal(0, 2, (h, w, 1)), 0, 255).astype(np.uint8)


def notas(**k): return {**{q: 0.0 for q in cortinas.TELA}, **k}


def test_el_color_no_cuenta_la_ventana():
    im = tela((52, 48, 42)); g = np.full((400, 60, 3), (235, 246, 238), np.uint8); f = np.concatenate([g, im], 1); s = np.zeros(f.shape[:2], bool); s[:, 60:] = True
    r = cortinas.mirar(f, np.ones(f.shape[:2], bool), PX, notas(lisa=.9), lambda z: s); assert r["clase"] == "lisa" and max(r["color"]) < 80 and "foto" not in r


def test_las_rayas_de_verdad_y_los_pliegues():
    s = lambda z: np.ones(z.shape[:2], bool); im = tela((150, 90, 60), .5); r = cortinas.mirar(im, s(im), PX, notas(rayas=.98), s); assert r["clase"] == "rayas" and r["rayas"] > .15 and r["trozo"][3] > 1.5
    L = r["foto"].astype(float).mean(-1); assert L.std(1).max() < 1 and L.mean(1).std() > 12                              # rectas de lado a lado, y se ven
    im = tela((150, 90, 60)); r = cortinas.mirar(im, s(im), PX, notas(rayas=.68), s); assert r["clase"] == "lisa" and r["rayas"] < .1      # los pliegues no son rayas


def test_la_pareja_lleva_la_misma_tela(tmp_path):
    t = type("T", (), dict(ruta=lambda self, *a: str(tmp_path / a[-1]), log=lambda self, m: None))(); F = np.zeros((300, 60, 3), np.uint8) + 90
    A = dict(color=[213, 145, 145], caja=dict(z0=0.02, z1=2.22), _tela=dict(clase="estampada", color=[122, 67, 20], foto=F[:200], trozo=[0, .6, .2, 1.0])); B = dict(color=[151, 89, 32], caja=dict(z0=0.02, z1=2.22), _tela=dict(clase="estampada", color=[125, 70, 22], foto=F, trozo=[.05, .4, .3, 1.5])); C = dict(color=[240, 240, 240], caja=dict(z0=0.02, z1=2.22), _tela=dict(clase="visillo", color=[240, 240, 240]))
    assert cortinas.misma_tela(t, [A, B, C]) == 2 and A["color"] == B["color"] == [125, 70, 22] and A["tela_m"] == [.05, .3, .3, 1.5] and "tela_m" not in C and Image.open(str(tmp_path / "cortina_tela.png")).size == (60, 300)


def test_la_pareja_cuelga_de_una_sola_barra():
    import math
    s = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "modelos_casa.py"), encoding="utf8").read(); d = dict(math=math); exec(s[s.index("def barras_de_cortina"):s.index("def cortina_tela")], d); c = lambda x, y, yaw=0.0, z1=2.1: dict(tipo="cortina", caja=dict(cx=x, cy=y, sx=.4, sy=.1, yaw=yaw, z0=0, z1=z1))
    O = [c(0, 0), c(1.5, .02), c(5, 0), c(0, 3)]; d["barras_de_cortina"](O); assert O[1]["barra"] is False and abs(O[0]["barra"][0] + .28) < 1e-6 and abs(O[0]["barra"][1] - 1.78) < 1e-6 and O[2]["barra"] == O[3]["barra"]
    O = [c(0, 0, math.pi / 2), c(0, 1.4, math.pi / 2)]; d["barras_de_cortina"](O); assert O[1]["barra"] is False and abs(O[0]["barra"][1] - 1.68) < 1e-6


def test_unas_lamas_grises_no_son_azules():
    n = {k: 0.0 for k in cortinas.CLARO}; g = cortinas.sin_azul([153, 225, 246], {**n, "grey": .5, "light grey": .3, "blue": .05}); assert max(g) - min(g) < 20      # el azul de la calle, fuera
    assert cortinas.sin_azul([90, 120, 180], {**n, "blue": .8, "grey": .1}) == [90, 120, 180] and cortinas.sin_azul([200, 190, 170], {**n, "white": .9}) == [200, 190, 170]      # una azul de verdad, y una crema, como están




def test_la_tira_de_pared_no_es_la_cortina():
    """(1 ene) 42446595: una cortina verde azulada salía naranja, que era la pared con la bombilla"""
    import cortinas
    class T:
        def log(self, *a): pass
    def co(c, sx, **n): return dict(color=list(c), opaca=True, caja=dict(sx=sx, z0=0, z1=2.2), _tela=dict(clase="lisa", color=list(c), notas=n))
    hacer = lambda: [co([145, 103, 63], 0.14, lisa=.16, rayas=.11, estampada=.01, visillo=.11, otro=.55), co([16, 46, 47], 0.62, lisa=.93, rayas=.05, otro=0.0), co([13, 48, 51], 0.61, lisa=.66, rayas=.08, estampada=.24)]
    N = hacer(); assert cortinas.es_la_pared(T(), N, lambda o: [149, 109, 66]) == 1 and N[0]["color"] == [16, 46, 47]
    N = hacer(); assert cortinas.es_la_pared(T(), N, lambda o: [230, 225, 215]) == 0 and N[0]["color"] == [145, 103, 63]      # no es la pared: será su tela
    N = hacer()[:1] * 2; assert cortinas.es_la_pared(T(), N, lambda o: [149, 109, 66]) == 0      # ninguna se ve bien


def test_lo_visto_en_la_pared_se_guarda():
    """(1 ene) repartir_pinturas igualaba la pared naranja con las demás y la tira de 42446595 ya no se le parecía"""
    import etapa_detalle as ed
    W = [dict(nombre="a", _crudo=[149, 109, 66], color_liso=[1, 1, 1]), dict(nombre="b", _crudo=[140, 137, 128], color_liso=[1, 1, 1])]
    ed.repartir_pinturas(W, lambda w: 2.0); assert W[0]["_visto"] == [149, 109, 66]


def test_la_cortina_del_rincon():
    import cortinas
    class T:
        def log(self, *a): pass
    co = lambda c, sx, **n: dict(color=list(c), opaca=True, caja=dict(sx=sx, z0=0, z1=2.2), _tela=dict(clase="lisa", color=list(c), notas=n))
    N = [co([145, 103, 63], 0.14, lisa=.16, otro=.55), co([16, 46, 47], 0.62, lisa=.93)]; assert cortinas.es_la_pared(T(), N, lambda o: [[118, 103, 84], [149, 109, 66]]) == 1 and N[0]["color"] == [16, 46, 47]


def test_la_crema_no_sale_naranja():
    """(2 ene) 47430074 y 47895824"""
    n = {k: 0.0 for k in cortinas.CLARO}; v = lambda c: (max(c) - min(c)) / max(c)
    for c in ([190, 124, 74], [220, 168, 106]): q = cortinas.sin_naranja(c, {**n, "cream": .45, "beige": .35, "gold": .1}); assert .3 < v(q) < .38 and q[0] > q[1] > q[2] and abs(sum(q) - sum(c)) < 45
    assert cortinas.sin_naranja([190, 124, 74], {**n, "orange": .5, "gold": .3, "beige": .2}) == [190, 124, 74] and cortinas.sin_naranja([215, 195, 165], {**n, "beige": .9}) == [215, 195, 165]
