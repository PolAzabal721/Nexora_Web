"""(29 dic) lo que falló en la ronda 7: la chimenea que tapaba la cama y el frente de ladrillo"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_la_chimenea_del_saliente():
    import chimeneas
    D = [("fireplace", .42, .02, .99, .115, .615), ("fireplace", .31, .29, .73, .12, .38), ("mantelpiece", .35, .02, 1., .115, .615)]; q = chimeneas.en_el_saliente(D, 1.33, 2.0); assert q and abs(q["u1"] - 1.32) < .02 and abs(q["z1"] - 1.23) < .01
    assert chimeneas.en_el_saliente([("fireplace mantelpiece", .41, .38, .95, .01, .63), ("fireplace", .31, .2, .9, 0, .3)], 1.68, 2.0) is None      # una vitrina


def test_el_color_del_ladrillo_sin_las_juntas():
    import cocina
    from PIL import Image
    im = np.zeros((60, 200, 3), np.uint8) + np.array([178, 84, 58], np.uint8); im[::6] = (200, 190, 175); im[:, 150:] = (40, 60, 160); c = cocina.color_de_ladrillo([Image.fromarray(im)]); assert max(abs(a - b) for a, b in zip(c, (178, 84, 58))) < 6


class _T:
    def __init__(self): self.dicho = []
    def log(self, m): self.dicho.append(m)
    def ruta(self, *a): return "/no/hay"


def test_sin_respaldo():
    """la pieza baja de un sofá modular: ni respaldo ni brazos, y el sofá que se midió con ella dentro se queda en lo suyo"""
    import sofas
    r = np.random.default_rng(0)
    def bloque(cx, cy, sx, sy, z, alto=None):
        n = 9000; P = np.c_[cx + (r.random(n) - 0.5) * sx, cy + (r.random(n) - 0.5) * sy, z * (0.3 + 0.7 * r.random(n))]
        if alto: m = P[:, 1] > cy + sy / 2 - 0.25; P[m, 2] = 0.3 + (alto - 0.3) * r.random(m.sum())
        return P
    X = np.concatenate([bloque(0, 0, 1.5, 1.0, 0.42, 0.85), bloque(1.25, 0, 1.0, 1.0, 0.42)]); caja = lambda cx, sx, z1: dict(cx=cx, cy=0.0, sx=sx, sy=1.0, yaw=0.0, z0=0.0, z1=z1)
    O = [dict(tipo="sofa", nombre="sofá", caja=caja(0.45, 2.4, 0.85), color=[1, 2, 3]), dict(tipo="sillon", nombre="sillón", caja=caja(1.25, 1.0, 0.45), color=[1, 2, 3])]; t = _T()
    assert sofas.sin_respaldo(t, O, X) == 1 and O[1]["sin_respaldo"] and not O[0].get("sin_respaldo")
    assert abs(O[0]["caja"]["sx"] - 1.5) < 0.06 and abs(O[0]["caja"]["cx"]) < 0.05, O[0]["caja"]
    O = [dict(tipo="sillon", nombre="sillón", caja=caja(0.0, 1.5, 0.60), color=[1, 2, 3])]; assert sofas.sin_respaldo(t, O, X) == 0      # este sí tiene respaldo


def test_pintura_oscura():
    import pared_blanco as pb
    W = [dict(nombre=f"p{i}", color_liso=c) for i, c in enumerate([[99, 131, 157], [99, 131, 157], [90, 90, 90], [61, 54, 47], [35, 41, 47]])]; M = {"p0": [76, 91, 113], "p1": [94, 106, 123], "p2": [77, 84, 104], "p3": [95, 107, 130]}
    f = lambda e, c, w: dict(color=M[w["nombre"]], fotos=10, dispersion=0.2) if w["nombre"] in M else None
    e = dict(paredes=W, rodapie=dict(color=[222, 220, 215])); assert pb.oscuras(_T(), e, None, f) == 5 and all(w["color_liso"] == W[0]["color_liso"] for w in W) and abs(W[0]["color_liso"][0] - 85) < 9
    M.update(p2=[180, 60, 50], p3=[40, 120, 40]); e["paredes"] = [dict(w, color_liso=[99, 100, 90]) for w in W]; assert pb.oscuras(_T(), e, None, f) == 0      # cada una de un color: no se toca
    e["rodapie"] = dict(color=[120, 80, 50]); assert pb.oscuras(_T(), e, None, f) == 0


def test_tela_de_flores():
    """los trozos de flores cosidos dan un paño de un metro con sus colores"""
    import telas
    r = np.random.default_rng(1); E = []
    for k in range(4):
        z = np.full((130, 130, 3), (200, 190, 165), np.uint8); yy, xx = np.mgrid[:130, :130]
        for _ in range(9): c = r.integers(0, 130, 2); m = (yy - c[0]) ** 2 + (xx - c[1]) ** 2 < 14 ** 2; z[m] = (190, 110, 115) if r.random() < 0.5 else (110, 130, 90)
        E.append(z)
    G, c = telas.tejida_grande(E, 300); assert G.shape == (300, 300, 3) and G.reshape(-1, 3).std(0).max() > 12 and abs(c[0] - 200) < 20
    assert telas.tejida_grande([E[0][:60, :60]], 300)[0] is None
    from PIL import Image
    liso = Image.fromarray(np.full((90, 90, 3), 150, np.uint8)); a = np.full((90, 90, 3), 150, np.uint8); a[50:] = 60; assert telas._pliegue(liso) < 0.01 < 0.3 < telas._pliegue(Image.fromarray(a))


def test_ladrillo_que_no_se_borra():
    """al aclarar los colores, el frente se volvía a pintar como un azulejo liso"""
    import cocina
    G = cocina.pintar_azulejo(dict(ladrillo=True, color=[180, 80, 55], junta=[200, 195, 185], ancho=0.6, alto=0.6)); assert G[..., 1].std() > 12


def test_la_placa_con_cazuelas():
    import cocina
    a = dict(cx=0, cy=0, sx=0.6, sy=0.5, yaw=0.0); assert cocina.encima_de(a, dict(a, sx=0.7, sy=0.6)) > 0.95 and cocina.encima_de(a, dict(a, cx=0.5)) < 0.3


def test_aguas_sin_cosas():
    """un aplique solo en la pared no es el dibujo de la pared"""
    import aguas
    from scipy import ndimage
    b = ndimage.gaussian_filter(np.random.default_rng(0).normal(size=(300, 300)), 6); b *= 0.05 / b.std(); assert not aguas.con_cosa(b)
    b = 0.3 * b; b[120:160, 100:150] = -0.5; assert aguas.con_cosa(b)


def test_la_cortina_que_se_ve():
    import cortinas
    a, b = dict(notas=dict(lisa=.22, rayas=.15, estampada=.01, otro=.45)), dict(notas=dict(lisa=.75, rayas=.18, estampada=.01, otro=.01))
    assert cortinas.la_buena(a, b) == 1 and cortinas.la_buena(b, a) == 0 and cortinas.la_buena(b, b) is None and cortinas.la_buena(None, b) == 1


def test_madera_o_pintado():
    import blancos
    o = dict(madera=True, color_frente=[117, 98, 74], paneles=[dict(tipo="cajon", madera=True, color=[117, 98, 74])]); assert blancos.madera_o_pintado(o, dict(claro=.96, madera=.0)) == "pintado" and not o["madera"] and not o["paneles"][0]["madera"]
    o = dict(color_frente=[107, 59, 33], paneles=[]); assert blancos.madera_o_pintado(o, dict(claro=.04, madera=.84)) == "madera" and o["madera"]
    o = dict(madera=True, color_frente=[107, 59, 33]); assert blancos.madera_o_pintado(o, dict(claro=.3, madera=.4)) is None


def test_la_cama_a_la_pared():
    import etapa_detalle as ed
    W = [dict(a=[0, 3], b=[4, 3]), dict(a=[4, 3], b=[4, 0]), dict(a=[4, 0], b=[0, 0]), dict(a=[0, 0], b=[0, 3])]; b = dict(cx=2.0, cy=1.9, sx=1.4, sy=2.0, yaw=0.0)
    pi, ca = ed.lados_a_pared(b, "y1", W); assert abs(pi - 0.1) < 1e-6 and abs(ca - 0.9) < 1e-6


def test_madera_de_los_brazos():
    import sofas
    n = lambda I, D: np.array([[.02, .7, .1, .1, .04, .02, .02]]); o = dict(nombre="x", color_patas=[232, 247, 222]); assert sofas.madera_de_los_brazos(_T(), o, None, [], n) and sofas.es_tono_de_madera(o["color_patas"]) and max(o["color_patas"]) < 110
    o = dict(color_patas=[140, 90, 50]); assert not sofas.madera_de_los_brazos(_T(), o, None, [], n) and o["color_patas"] == [140, 90, 50]


if __name__ == "__main__":
    for f in [v for k, v in list(globals().items()) if k.startswith("test_")]: f(); print("bien:", f.__name__)
