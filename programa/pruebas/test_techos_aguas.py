import os, sys, math
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import techos, aguas, geometria as g

B = dict(x0=0.0, x1=5.0, y0=0.0, y1=4.0)


def _mirada(n, c, p, an=0.5, al=0.4, voto=0.5, z=None, corta=0, ruido=0.0, r=np.random.default_rng(0)):
    c, p = np.array(c, float), np.array(p, float); d = p - c; t = np.linalg.norm(d); d = d / t + r.normal(0, ruido, 3); return dict(n=n, c=c, d=d / np.linalg.norm(d), an=an / t, al=al / t, voto=voto, et="chandelier", corta=corta, z=t if z is None else z, foto=None, area=100.0)


def test_una_arana_vista_en_varias_fotos():
    p = (2.6, 1.7, 2.1); L = [_mirada(i, c, p, ruido=0.012) for i, c in enumerate([(0.5, 0.5, 1.5), (4.4, 0.6, 1.4), (1.0, 3.5, 1.6), (4.0, 3.4, 1.5)])]; R = techos.cruzar(L, B, 2.6)
    assert len(R) == 1 and np.linalg.norm(R[0][0] - p) < 0.12 and len(R[0][1]) == 4, R


def test_dos_lamparas_no_se_mezclan():
    P = [(1.2, 1.2, 2.2), (3.8, 2.9, 2.2)]; C = [(0.4, 3.5, 1.5), (4.6, 0.5, 1.5), (2.5, 0.4, 1.4)]; L = [_mirada(i, c, p, ruido=0.008) for i, c in enumerate(C) for p in P]; R = sorted(techos.cruzar(L, B, 2.6), key=lambda q: q[0][0])
    assert len(R) == 2 and all(np.linalg.norm(r[0] - p) < 0.15 for r, p in zip(R, P)), R


def test_una_sola_foto_solo_vale_pegada_al_techo():
    ok = _mirada(0, (1.0, 1.0, 1.5), (2.5, 2.0, 2.55), voto=0.7); lejos = _mirada(0, (1.0, 1.0, 1.5), (2.5, 2.0, 2.55), voto=0.7, z=0.9)
    assert len(techos.cruzar([ok], B, 2.6)) == 1 and not techos.cruzar([lejos], B, 2.6) and not techos.cruzar([dict(ok, voto=0.4)], B, 2.6)


def test_una_lampara_de_pie_no_cuelga_del_techo():
    p = (2.0, 2.0, 1.1); L = [_mirada(i, c, p) for i, c in enumerate([(0.5, 0.5, 1.5), (4.4, 0.6, 1.4), (1.0, 3.5, 1.6)])]
    assert not techos.cruzar(L, B, 2.6)


def _manchas(h, w, f, semilla=1):
    from scipy import ndimage
    z = ndimage.gaussian_filter(np.random.default_rng(semilla).normal(size=(h, w)), 7); return f * z / z.std()


def test_aguas_solo_si_se_marcan():
    im = lambda f: np.clip(130 * np.exp(_manchas(320, 480, f))[..., None] * np.ones(3), 0, 255).astype(np.uint8); li = np.ones((320, 480), bool)
    assert aguas.marcado(*aguas.resto(im(0.05), li, 160), 160)[0] > 0.028 > aguas.marcado(*aguas.resto(im(0.006), li, 160), 160)[0]


def test_aguas_costuras_no_se_repiten():
    li = np.ones((320, 480), bool); a, b = _manchas(320, 480, .05, 1), _manchas(320, 480, .05, 2)
    assert aguas.se_repite(a, li, np.roll(a, 3, 1), li, 160) > 0.8 and aguas.se_repite(a, li, b, li, 160) < 0.35


def test_trozo_repetible_sin_junta():
    a = aguas.repetible(_manchas(300, 300, .05)); assert a.shape[0] == a.shape[1]
    j = max(np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0] - a[-1]).mean()); assert j < 3.0 * np.abs(np.diff(a, axis=1)).mean()


def test_rellenar_no_deja_negro():
    for q in ((585, 164), (400, 1300), (97, 640)):
        a = np.full((*q, 3), np.nan, np.float32); a[-20:, -20:] = (90, 120, 150); f = g.rellenar(a); assert np.abs(f - (90, 120, 150)).max() < 1


def _pared(rayas=(), px=160, L=3.0, H=2.6, ruido=2.0, semilla=0):
    r = np.random.default_rng(semilla); a = np.full((int(H * px), int(L * px)), 190.0) + r.normal(0, ruido, (int(H * px), int(L * px))); h = a.shape[0]
    for z, al in rayas: k0, k1 = int(h - (z + al / 2) * px), int(h - (z - al / 2) * px); a[k0:k1] += 14; a[k1:k1 + 3] -= 22; a[k0 - 2:k0] -= 10
    return np.clip(np.repeat(a[..., None], 3, 2), 0, 255).astype(np.uint8), np.ones(a.shape, bool), px


class _T:
    def log(self, *a): pass


def test_molduras_a_la_misma_altura():
    import molduras
    e = {}; M, ro = molduras.poner(_T(), e, {"n": _pared([(0.9, .06), (2.05, .05)]), "s": _pared([(0.92, .06), (2.06, .05)], semilla=1), "e": _pared([], semilla=2)}, 2.6)
    assert [m["tipo"] for m in M] == ["media", "alta"] and abs(M[0]["z"] - 0.91) < 0.04 and abs(M[1]["z"] - 2.055) < 0.04, M


def test_sin_molduras_no_inventa():
    import molduras
    assert molduras.poner(_T(), {}, {"n": _pared([]), "s": _pared([(1.2, .05)], L=0.7, semilla=3), "e": _pared([], semilla=4), "o": _pared([], semilla=5)}, 2.6)[0] == []


def test_junta_de_la_nevera():
    import neveras
    r = np.random.default_rng(0); a = np.full((540, 180, 3), 182.0) + r.normal(0, 2, (540, 180, 1)); a[330:333] -= 40; im = np.clip(a, 0, 255).astype(np.uint8); v = np.ones(im.shape[:2], bool)
    q = neveras.raya(im, v, 300); assert q is not None and abs(q - 331 / 540) < 0.01
    liso = np.clip(np.full((540, 180, 3), 182.0) + r.normal(0, 2, (540, 180, 1)), 0, 255).astype(np.uint8); assert neveras.raya(liso, v, 300) is None


def test_cuadro_a_la_luz_de_su_pared(tmp_path):
    import cuadros
    from PIL import Image
    f = str(tmp_path / "c.jpg"); Image.fromarray(np.full((60, 60, 3), (70, 60, 50), np.uint8)).save(f, quality=95); P = [dict(color_liso=[220, 218, 212], cuadros=[dict(textura="c.jpg", z0=1.2, z1=1.6, _anillo=[104.0, 96.0, 84.0], marco=[42, 40, 38])])]
    assert cuadros.a_la_luz(P, lambda n: f) == 1; c = np.asarray(Image.open(f)).reshape(-1, 3).mean(0); assert c.mean() > 115 and max(c) - min(c) < 26 and "_anillo" not in P[0]["cuadros"][0] and P[0]["cuadros"][0]["marco"] == [42, 40, 38]


def test_de_pie_dos_fotos_o_una_muy_clara():
    import de_pie
    q = lambda n, x, voto, base=True, tipo="planta": dict(tipo=tipo, x=x, y=1.0, an=0.5, al=1.2, voto=voto, color=[60, 90, 50], foto=None, lado=90, base=base, mira=0.0, maceta=None, n=n)
    R = de_pie.juntar([q(0, 1.0, 0.4), q(1, 1.15, 0.35), q(0, 3.0, 0.4), q(2, 4.2, 0.62, tipo="cesta")]); assert sorted((r["tipo"], r["veces"]) for r in R) == [("cesta", 1), ("planta", 2)]


def test_un_cuadro_no_es_papel_pintado():
    """(24 dic) un cuadro de rayas grande, sin marco, en una pared lisa: no se repite por toda la pared; un papel de rayas de verdad, sí"""
    import aguas
    r = np.random.default_rng(0); px = 100; h, w = 240, 320; ra = np.repeat(r.uniform(-0.25, 0.25, 160), 2)[None, :] * np.ones((h, 1)); lib = np.ones((h, w), bool); cuadro = np.zeros((h, w), np.float32); cuadro[60:190, 60:250] = ra[60:190, 60:250]; cuadro += r.normal(0, 0.004, (h, w))
    f = aguas.marcado(ra.astype(np.float32), lib, px)[0]; assert aguas.cubre(ra.astype(np.float32), lib, px, f) > 0.9 and aguas.cubre(cuadro, lib, px, f) < 0.6


def test_rodapie_blanco_con_luz_de_bombilla():
    """(24 dic) un rodapié blanco con la luz tostada y el reflejo del suelo se dibujaba de roble: se compara con la pared de encima"""
    import etapa_detalle as ed
    px, H = 160, 2.5; h, w = int(H * px), 300; luz = np.array([1.0, 0.86, 0.66]); r = np.random.default_rng(0)
    def pared(rod): im = np.zeros((h, w, 3)) + np.array([200, 198, 192]) * luz; im[h - int(.12 * px):] = np.array(rod) * luz * 0.86; return np.clip(im + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8)
    b, _ = ed.franjas(pared([165, 163, 158]), np.ones((h, w), bool), [], H, px); m, _ = ed.franjas(pared([150, 112, 70]), np.ones((h, w), bool), [], H, px); assert ed.rodapie_pintado(b["tinte"], b["claro"]) and not ed.rodapie_pintado(m["tinte"], m["claro"]), (b, m)


def test_un_recorte_corrido_vuelve_a_su_sitio():
    """(25 dic) la foto nítida de un cuadro sale de otra foto que la pared: si cae 9 cm más arriba, se cortaba el marco y se cogía pared por abajo"""
    import etapa_detalle as ed
    r = np.random.default_rng(0); W = np.full((500, 600, 3), 170, np.uint8); D = r.integers(0, 255, (8, 10, 3)).astype(np.uint8); D = np.kron(D, np.ones((10, 10, 1), np.uint8)); W[200:280, 300:400] = D; q = dict(u0=1.5, u1=2.0, z0=1.1, z1=1.5); px, m, k = 200, .07, .22; V = np.ones((500, 600), bool)
    G = lambda s, m_: W[int(500 - (q["z1"] + m_) * px) + s:int(500 - (q["z0"] - m_) * px) + s, int((q["u0"] - m_) * px):int((q["u1"] + m_) * px)]
    assert ed.corrimiento(G(0, m), px, W, V, px, q, m, 0.0)[2] > .97 and ed.corrimiento(G(18, m), px, W, V, px, q, m, 0.0)[2] < .6
    a = ed.corrimiento(G(18, m + k), px, W, V, px, q, m, k); assert abs(a[1] - .09) < .015 and abs(a[0]) < .015 and a[2] > .9


def test_la_encimera_quemada_por_la_ventana_no_cuenta():
    import cocina
    im = np.full((200, 400, 3), (120, 90, 70), np.uint8); im[:, 100:] = 255; v = np.ones((200, 400), bool); q = cocina.sin_quemar(im, v); assert q[:, :90].all() and not q[:, 100:].any()
    im[:] = (225, 224, 220); assert cocina.sin_quemar(im, v).all()                                                            # una blanca bien expuesta se queda entera


def test_la_repisa_de_una_ventana_no_es_una_moldura():
    import molduras
    im, lib, px = _pared([(0.9, .06), (2.05, .05)]); L = im.shape[1] / px; V = [dict(u0=0.5, u1=L - 0.5, z0=0.9, z1=2.0)]; assert molduras.de_alfeizar(im, lib, px, 0.9, V) and not molduras.de_alfeizar(im, lib, px, 0.9, [dict(u0=0.2, u1=0.5, z0=0.9, z1=2.0)])      # si sigue por toda la pared, sí lo es
    assert not molduras.de_alfeizar(im, lib, px, 0.9, [dict(u0=0.5, u1=L - 0.5, z0=1.1, z1=2.0)]) and not molduras.de_alfeizar(im, lib, px, 2.05, V)


