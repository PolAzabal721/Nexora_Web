import os, sys, math, types, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etapa_objetos as eo
T = types.SimpleNamespace(log=lambda m: None); R = np.random.default_rng(0)
def trozo(x0, x1, y0, y1, z0, z1, n=900): return np.c_[R.uniform(x0, x1, n), R.uniform(y0, y1, n), R.uniform(z0, z1, n)]
def monta(*L):
    X = np.concatenate(L); o = []; k = 0
    for i, q in enumerate(L): idx = list(range(k, k + len(q))); k += len(q); o.append(dict(id=i, tipo="silla", nombre=f"silla {i}", idx=idx, caja=eo.obb_xy(q), detecciones=9 - i))
    return X, o, np.arange(len(X))


def test_respaldo_y_asiento_son_una_silla():
    X, o, s = monta(trozo(0, .45, 0, .4, .05, .5), trozo(0, .45, .42, .52, .5, .95)); r = eo.sillas_dobles(T, o, X, [], s); assert len(r) == 1 and r[0]["caja"]["z1"] > 0.85


def test_dos_sillas_juntas_siguen_siendo_dos():
    X, o, s = monta(trozo(0, .45, 0, .5, .05, .95), trozo(.55, 1.0, 0, .5, .05, .95)); assert len(eo.sillas_dobles(T, o, X, [], s)) == 2


def test_teclado_sobre_la_mesa_no_es_silla():
    X, o, s = monta(trozo(0, .45, 0, .5, .05, .95), trozo(.6, 1.1, -.3, 0, .73, .81)); r = eo.sillas_dobles(T, o, X, [], s); assert len(r) == 1 and r[0]["id"] == 0


def _bano(n_banera, n_silla, con_inodoro):
    r = np.random.default_rng(1); P = np.c_[r.uniform(0.0, 1.5, 600), r.uniform(0.0, 0.7, 600), r.uniform(0.05, 0.55, 600)]; W = np.c_[r.uniform(1.8, 2.2, 400), r.uniform(0.0, 0.6, 400), r.uniform(0.05, 0.8, 400)]
    X = np.r_[P, W]; C = np.full((1000, 3), 200, np.uint8); ins = lambda t, n, a, b: dict(tipo=t, n=n, votos={i: n for i in range(a, b)}, tipos={t: n * 0.8}); L = [ins("banera", n_banera, 0, 600)] + ([ins("inodoro", 5, 600, 1000)] if con_inodoro else [])
    silla = dict(id=0, tipo="silla", nombre="silla", detecciones=n_silla, caja=dict(cx=.75, cy=.35, sx=.6, sy=.5, yaw=0.0, z0=0.0, z1=.9), idx=[0]); med = dict(caja=dict(x0=0.0, x1=2.5, y0=0.0, y1=2.5))
    eo.CFG["recortes"] = False; return sorted(o["tipo"] for o in eo.sanitarios(T, L, [silla], np.arange(1000), X, C, med, 0.4, []))


def test_una_banera_dudosa_no_se_come_una_silla():
    assert _bano(4, 9, False) == ["silla"]; assert "silla" in _bano(4, 9, True); assert _bano(12, 3, True) == ["banera", "inodoro"]


def test_respaldo_por_los_puntos_de_arriba():
    import etapa_escena as es
    a = math.radians(140); u = np.array([math.cos(a), math.sin(a)]); P = np.c_[R.normal(1 + .24 * u[0], .06, 600), R.normal(2 + .24 * u[1], .06, 600), R.uniform(.5, .8, 600)]; v = es.respaldo(P, dict(cx=1, cy=2, sx=.6, sy=.55, yaw=.2, z1=.54), (0, 0)); assert v @ u > .97
    v = es.respaldo(P[:10], dict(cx=1, cy=2, sx=.6, sy=.55, yaw=.2, z1=.54), (0, 0)); assert v @ np.array([1, 2]) / 5 ** .5 > .99      # sin puntos: de espaldas a la pared, mirando al centro


def test_carcasa_de_plastico_no_pasa_de_91():
    """(31 dic) borrosa y de 95 cm de alto: no es una carcasa"""
    import sillas
    d = {k: 0.05 for k in sillas.QUE}; d.update(concha=0.36, alta=0.20); b = lambda z: dict(caja=dict(sx=0.47, sy=0.47, z0=0.0, z1=z))
    p = sillas.por_medidas(b(0.95), d); assert max(p, key=p.get) == "alta"; p = sillas.por_medidas(b(0.82), d); assert max(p, key=p.get) == "concha"
