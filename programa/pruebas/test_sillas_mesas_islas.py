"""(24 dic) Sillas de la misma mesa, forma de las mesas, islas de cocina y muebles que no siguen hasta el techo."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cocina, frentes, mesas, sillas


class T:
    def __init__(s): s.l = []
    def log(s, x): s.l.append(x)


def caja(cx=0., cy=0., sx=1., sy=1., z0=0., z1=1., yaw=0.): return dict(cx=cx, cy=cy, sx=sx, sy=sy, z0=z0, z1=z1, yaw=yaw)
def silla(i, x, y, **k): return dict(id=i, tipo="silla", nombre=f"silla {i}", caja=caja(x, y, 0.47, 0.47, 0, 0.9), color=[60, 58, 55], **k)
def notas(**k): d = {q: 0.01 for q in sillas.QUE}; d.update(k); s = sum(d.values()); return {q: v / s for q, v in d.items()}


def test_sillas_de_la_misma_mesa_van_juntas():
    m = dict(id=9, tipo="mesa", caja=caja(0, 0, 1.6, 0.9, 0, 0.75)); O = [m, silla(1, -0.5, 0.7), silla(2, 0.5, 0.7), silla(3, 0, -0.7), silla(4, 4.0, 3.0)]
    G = sorted(sorted(o["id"] for o in g) for g in sillas.grupos(O)); assert G == [[1, 2, 3], [4]]


def test_entre_varias_dudas_sale_una_clara():
    D = [notas(patin=0.40, oficina=0.35), notas(patin=0.45, tapizada=0.30), notas(alta=0.42, patin=0.36), notas(patin=0.38, oficina=0.36)]; J = sillas.juntar(D); assert max(J, key=J.get) == "patin" and J["patin"] > 0.8


def test_una_foto_mala_no_manda():
    D = [notas(madera=0.8), notas(madera=0.7), notas(taburete=0.97)]; J = sillas.juntar(D); assert max(J, key=J.get) == "madera"


def test_un_taburete_no_pasa_de_ochenta():
    d = sillas.por_medidas(silla(1, 0, 0), notas(taburete=0.6, madera=0.3)); assert d["madera"] > d["taburete"]


def test_a_juego_iguala_color_y_patas():
    A = [silla(1, 0, 0, _juego=1, material="piel", color_patas=[180, 180, 182], patas_que="metal"), silla(2, 1, 0, _juego=1, material="piel", color_patas=[60, 60, 62]), silla(3, 2, 0, _juego=1, patas_que="metal"), silla(4, 5, 5)]
    A[2]["color"] = [86, 80, 74]; A[3]["color"] = [200, 30, 30]; sillas.a_juego(A); assert A[0]["color"] == A[1]["color"] == A[2]["color"] and A[2]["material"] == "piel" and A[1]["patas_que"] == "metal" and A[3]["color"] == [200, 30, 30]


def test_mesa_redonda_de_cristal_aunque_la_nube_diga_otra_cosa():
    o = dict(caja=caja(sx=0.95, sy=0.90, z1=0.72)); f = dict(redonda=0.8, ovalada=0.1, esquinas=0.1); tb = dict(cristal=0.3, ahumado=0.5, madera=0.05, blanco=0.05, negro=0.05, piedra=0.02, mantel=0.03)
    assert mesas.decidir(o, f, tb, esq=0.08)[:2] == ("redonda", "ahumado")


def test_mesa_alargada_no_es_redonda():
    o = dict(caja=caja(sx=1.8, sy=0.9, z1=0.75)); f = dict(redonda=0.6, ovalada=0.1, esquinas=0.3); tb = dict(cristal=0.1, ahumado=0.0, madera=0.7, blanco=0.1, negro=0.0, piedra=0.0, mantel=0.1); q, m, _ = mesas.decidir(o, f, tb); assert q == "esquinas" and m == "madera"


def test_la_pared_de_detras_no_es_mueble():
    r = np.random.default_rng(0); b = caja(0, 0, 1.0, 0.45, 0, 1.0); n = 800; u = r.uniform(-0.45, 0.45, n); z = r.uniform(1.05, 1.9, n); pared = np.stack([u, np.full(n, 0.225) + r.normal(0, 0.01, n), z], 1); frente = np.stack([u, np.full(n, -0.225) + r.normal(0, 0.01, n), z], 1)
    assert frentes.es_pared(pared, b, "y0", 1.05, 1.9) is True and frentes.es_pared(frente, b, "y0", 1.05, 1.9) is False and frentes.es_pared(pared[:20], b, "y0", 1.05, 1.9) is None


def test_isla_de_cocina():
    r = np.random.default_rng(0); n = 3000; b = caja(2, 1, 1.3, 0.8, 0, 1.08); X = np.stack([2 + r.uniform(-0.6, 0.6, n), 1 + r.uniform(-0.35, 0.35, n), 0.91 + r.normal(0, 0.004, n)], 1); N = np.tile([0, 0, 1.0], (n, 1))
    mk = lambda: dict(encimeras=[dict(z=0.92, color=[70, 70, 72], material=dict(id="Marble002", m=1.5))], objetos=[dict(id=1, tipo="armario", nombre="mueble alto", caja=dict(b))])
    e = mk(); cocina.islas(T(), e, None, X, N, lambda c, o: [62, 60, 60]); o = e["objetos"][0]; assert o["isla"]["material"]["id"] == "Marble002" and abs(o["caja"]["z1"] - 0.91) < 0.02
    e = mk(); cocina.islas(T(), e, None, X, N, lambda c, o: [190, 140, 90]); assert "isla" not in e["objetos"][0]
    e = mk(); X2 = X.copy(); X2[:, 2] += 0.12; cocina.islas(T(), e, None, X2, N, lambda c, o: [62, 60, 60]); assert "isla" not in e["objetos"][0]


def test_la_junta_del_azulejo_blanco_no_es_negra():
    """si no se ve ninguna pieza entera, la junta salía del color de los trastos que hay delante"""
    r = np.random.default_rng(0); px = 300; h, w = int(.16 * px), int(2.2 * px); im = np.zeros((h, w, 3), float) + (235, 236, 233)
    for x in np.arange(17, w, int(.2 * px)): im[:, x:x + 1] = (200, 201, 199)
    im[20:21] = (200, 201, 199); im = np.clip(im + r.normal(0, 3, im.shape), 0, 255); im[10:h, 100:240] = (20, 20, 22); im[5:h, 400:470] = (30, 30, 30); q = cocina.rejillas([(im.astype(np.uint8), np.ones((h, w), bool))], px); assert q and q["piezas"] < 3 and min(q["junta"]) > 140, q


def test_la_campana_va_encima_de_la_placa(monkeypatch):
    import campanas, plantas, verificador
    e = dict(medidas=dict(alto=2.5), paredes=[dict(nombre="pared_n", a=[0, 3], b=[4, 3])], objetos=[dict(id=1, tipo="mueble_bajo", caja=caja(2, 2.7, 3.0, 0.6, 0, 0.88))], encimeras=[dict(pared="pared_n", u0=0.5, u1=3.5, z=0.92, prof=0.62, color=[70, 70, 70], placas=[dict(u0=1.7, u1=2.3, d0=0.05, d1=0.55)])])
    monkeypatch.setattr(verificador, "_siglip", lambda: None); monkeypatch.setattr(verificador, "recortes", lambda *a, **k: [[np.zeros((40, 40, 3), np.uint8)]]); monkeypatch.setattr(campanas, "medir", lambda *a, **k: (1.68, 2.32, 1.58, 2.4, 0.6))
    monkeypatch.setattr(plantas, "_notas", lambda M, I, D, *a: {k: (0.8 if k in ("piramide", "gas") else 0.2 / (len(D) - 1)) for k in D}); campanas.poner(T(), e, None, None, None)
    o = next(o for o in e["objetos"] if o.get("campana")); b = o["caja"]; assert o["campana"] == "piramide" and abs(b["cx"] - 2.0) < 0.05 and abs(b["cy"] - 2.76) < 0.02 and abs(b["z0"] - 1.58) < 0.02 and b["z1"] > 2.4 and e["encimeras"][0]["placas"][0]["clase"] == "gas"
