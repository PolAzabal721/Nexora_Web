# (25 dic) Las cosas pequeñas: la misma en muchas fotos es una, en su sitio y con su tamaño; y la forma que sale de su silueta
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import geometria as g, menudo, siluetas

W, H, F = 480, 640, 520.0


def camara(c, a, i):
    """en c, mirando a a, con la foto derecha"""
    c, a = np.array(c, float), np.array(a, float); z = a - c; z /= np.linalg.norm(z); x = np.cross(z, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(z, x); R = np.stack([x, y, z])
    k = g.Camara(dict(R=R.tolist(), t=(-R @ c).tolist(), C=c.tolist(), w=W, h=H, fx=F, fy=F, cx=W / 2, cy=H / 2, dist=[0, 0, 0, 0], nombre=f"{i:03d}.jpg"), "."); k.libre = lambda: None; return k


COSAS = [("vase", (0.0, 0.0, 0.80), 0.16, 0.30), ("cup", (0.42, 0.05, 0.80), 0.09, 0.10), ("book", (-0.45, 0.0, 0.80), 0.22, 0.03)]


def casa(n=16):
    """una mesa a 80 cm con tres cosas, vista desde un arco → cámaras (con su mapa de distancias) y señales"""
    cams, D = [], {}
    for i in range(n):
        a = math.radians(-150 + 120 * i / (n - 1)); c = camara((1.7 * math.cos(a), 1.7 * math.sin(a), 1.35 + 0.25 * math.sin(i)), (0, 0, 0.88), i); L = []; P = np.zeros((H, W), np.float32)
        for e, (x, y, z), an, al in COSAS:
            t = np.linspace(0, 2 * math.pi, 40); q = np.concatenate([np.c_[x + an / 2 * np.cos(t), y + an / 2 * np.sin(t), np.full(40, z + h)] for h in (0, al)]); u, v, d = c.proyectar(q); u0, u1, v0, v1 = u.min(), u.max(), v.min(), v.max()
            if u0 < 0 or v0 < 0 or u1 > W or v1 > H: continue
            P[int(v0):int(v1), int(u0):int(u1)] = float(d.mean()) - an / 2; L.append((e, 0.8, u0 / W, u1 / W, 1 - v1 / H, 1 - v0 / H))
            if e == "vase": L.append(("bottle", 0.45, u0 / W + 0.002, u1 / W, 1 - v1 / H, 1 - v0 / H))      # el mismo recuadro con otro nombre
        c.profundidad = lambda P=P: P; cams.append(c); D[i] = L
    return cams, D


def test_cada_cosa_una_vez_y_en_su_sitio():
    cams, D = casa(); G = menudo.agrupar(cams, D); assert len(G) == 3, [q["tipo"] for q in G]
    for e, (x, y, z), an, al in COSAS:
        q = min(G, key=lambda q: np.hypot(q["X"][0] - x, q["X"][1] - y)); assert q["tipo"] == e; assert np.hypot(q["X"][0] - x, q["X"][1] - y) < 0.03, (e, q["X"]); assert abs(q["an"] - an) < 0.15 * an + 0.005, (e, q["an"]); assert q["veces"] >= 12


def test_el_alto_no_se_confunde_con_el_fondo():
    cams, D = casa(); G = {q["tipo"]: q for q in menudo.agrupar(cams, D)}; al, fo = menudo.alto_y_fondo(G["vase"], 1.0); assert abs(al - 0.30) < 0.03, al
    al, fo = menudo.alto_y_fondo(G["book"], 1.0); assert al < 0.06, al         # tumbado, visto desde arriba


def test_sin_mapa_de_distancias_tambien_sale():
    cams, D = casa()
    for c in cams: c.profundidad = lambda: None
    G = menudo.agrupar(cams, D); q = [q for q in G if q["tipo"] == "vase"]; assert len(q) == 1 and np.linalg.norm(q[0]["X"][:2]) < 0.04, [x["X"] for x in q]


def test_lo_que_sale_en_una_foto_no_cuenta():
    cams, D = casa(); D = {i: ([("kettle", 0.9, 0.4, 0.5, 0.3, 0.4)] if i == 3 else []) for i in D}; assert menudo.agrupar(cams, D) == []


def silueta_de(P, R, h, grados, px=400):
    """la silueta de un torno con perfil P, visto con ese ángulo hacia abajo"""
    s, k = math.sin(math.radians(grados)), math.cos(math.radians(grados)); M = np.zeros((int(h * px * 1.3) + 80, int(2.4 * R * px)), bool); y, x = np.mgrid[:M.shape[0], :M.shape[1]]; x = x - M.shape[1] / 2; base = M.shape[0] - 30 - R * px * s
    for z in np.linspace(0, 1, 160): r = np.interp(z, [q[1] for q in P], [q[0] for q in P]) * R * px; M |= (x / max(1, r)) ** 2 + ((y - (base - z * h * px * k)) / max(1, r * s)) ** 2 <= 1
    return M


def test_el_perfil_de_un_jarron_sale_de_su_silueta():
    P = [(0.5, 0), (0.8, 0.15), (1.0, 0.4), (0.7, 0.65), (0.35, 0.8), (0.45, 1.0)]
    for grados in (4, 18, 30):
        p = siluetas.perfil(silueta_de(P, 0.08, 0.26, grados), math.sin(math.radians(grados))); assert p is not None; e = [abs(r - np.interp(z, [q[1] for q in P], [q[0] for q in P])) for r, z in p[0]]; assert np.mean(e) < 0.09, (grados, np.round(e, 2)); assert abs(p[2] - 0.26 / 0.16) < 0.25, (grados, p[2])


def test_una_jarra_con_asa_no_es_de_torno():
    M = silueta_de([(0.8, 0), (1, 0.5), (0.8, 1)], 0.07, 0.2, 10); y, x = np.where(M); c = (int(y.mean()), int(x.max())); yy, xx = np.mgrid[:M.shape[0], :M.shape[1] + 40]; N = np.zeros_like(xx, bool); N[:, :M.shape[1]] = M; d = np.hypot(yy - c[0], xx - c[1]); N |= (d < 26) & (d > 14); assert siluetas.perfil(N, math.sin(math.radians(10))) is None


def test_los_colores_van_por_franjas():
    P = [(1.0, 0), (1.0, 1.0)]; M = silueta_de(P, 0.05, 0.2, 5); im = np.full(M.shape + (3,), 128, np.uint8); y = np.where(M.any(1))[0]; m = (y[0] + 2 * y[-1]) // 3; im[:m] = (230, 230, 225); im[m:] = (90, 90, 95); p = siluetas.perfil(M, math.sin(math.radians(5))); f = siluetas.franjas(im, M, p[0], p[1]); assert len(f) == 2, f; assert abs(f[0][1] - 1 / 3) < 0.12 and sum(f[0][2]) < 300 < sum(f[1][2]), f


def test_segunda_opinion_de_un_mueble():
    cams, D = casa(); b = dict(cx=0.0, cy=0.0, sx=0.16, sy=0.16, yaw=0.0, z0=0.80, z1=1.10); V, n = menudo.que_ve(cams, D, b); assert n >= 10 and max(V, key=V.get) == "vase" and V["vase"] / n > 0.6; V, n = menudo.que_ve(cams, D, dict(b, cx=0.0, cy=-0.55)); assert V.get("vase", 0) / max(1, n) < 0.2


class T:
    def __init__(self): self.dicho = []
    def log(self, m): self.dicho.append(m)


def _escena():
    return dict(medidas=dict(caja=dict(x0=-2, x1=2, y0=-2, y1=1.0), alto=2.5), objetos=[dict(id=1, tipo="mesa", color=[180, 140, 100], caja=dict(cx=0.0, cy=0.0, sx=1.4, sy=0.7, yaw=0.0, z0=0.0, z1=0.80))], encimeras=[], paredes=[dict(nombre="pared_n", a=[-2, 1.0], b=[2, 1.0], ventanas=[dict(u0=1.4, u1=2.6, z0=0.95, z1=2.0)], muretes=[], chimeneas=[])])


def test_se_dejan_en_la_mesa(monkeypatch):
    import cosas; from comun import CFG
    cams, D = casa(); monkeypatch.setattr(menudo, "mirar", lambda t, c: D); monkeypatch.setitem(CFG, "que_es", False); monkeypatch.setattr(cosas, "recorte", lambda c, q, X, tipo: dict(foto=np.zeros((30, 20, 3), np.uint8), lado=20, color=[120, 130, 140], mira=0.0)); esc = _escena(); S = cosas.apoyos(esc); C, aire = cosas.seguidas(T(), esc, cams, S, lambda *a: False)
    assert sorted(q["tipo"] for q in C) == ["jarron", "libros", "taza"], (C, aire); assert all(S[q["apoyo"]]["de"] == 1 for q in C); j = next(q for q in C if q["tipo"] == "jarron"); assert abs(j["u"]) < 0.03 and abs(j["v"]) < 0.03 and abs(j["al"] - 0.30) < 0.04; assert next(q for q in C if q["tipo"] == "libros")["al"] < 0.06


def test_la_repisa_se_hace_tan_honda_como_pide_la_maceta():
    import repisas
    esc = _escena(); S = repisas.apoyos(esc); assert len(S) == 1 and S[0]["repisa"] == ("ventana", "pared_n", 0) and abs(S[0]["cy"] - 1.01) < 1e-6; s = S[0]; c, k = math.cos(s["yaw"]), math.sin(s["yaw"])
    x, y = 0.1, 1.12; d = (x - s["cx"], y - s["cy"]); q = dict(tipo="planta", apoyo=0, u=d[0] * c + d[1] * k, v=-d[0] * k + d[1] * c, an=0.30, fo=0.30, an_maceta=0.14); assert repisas.ahondar(esc, S, [q]) == 1; v = esc["paredes"][0]["ventanas"][0]
    assert 0.19 < v["hondo"] < 0.22 and v["repisa"] >= 0.035; yy = s["cy"] + k * q["u"] + c * q["v"]; assert abs(yy - y) < 0.02, yy      # la maceta, donde estaba: 12 cm dentro del muro


def test_afinar_el_nombre_solo_si_cuadra_el_tamano():
    import cosas
    q = dict(tipo="botella", an=0.14, al=0.27, fo=0.14, que="rollo de cocina", que_voto=0.8, que2="aceite"); assert cosas._afinar(q) == "papel"; q = dict(tipo="botella", an=0.14, al=0.27, fo=0.14, que="taza", que_voto=0.8, que2="champú"); assert cosas._afinar(q) in ("botella", "bote")


def test_los_cojines_se_siguen_de_foto_en_foto():
    import cojines
    sofa = dict(id=0, tipo="sofa", color=[90, 90, 92], caja=dict(cx=0.0, cy=0.0, sx=2.0, sy=0.9, yaw=0.0, z0=0.0, z1=0.85)); cams = []
    for i in range(8): c = camara((-0.8 + 0.23 * i, -2.0, 1.4), (0, 0, 0.6), i); c.imagen = lambda: np.full((H, W, 3), (20, 60, 160), np.uint8); c.profundidad = lambda: None; cams.append(c)
    def grupo(x, y, z, an, voto, veces=6):
        L = []
        for i in range(veces):
            c = cams[i]; u, v, d = (float(k[0]) for k in c.proyectar(np.array([[x, y, z]]))); r = an * c.fx / d / 2; L.append(dict(foto=i, a=(u - r, v - r, u + r, v + r), an=2 * r, al=2 * r, px=(u, v), valor=voto, corte=False, votos={"pillow": voto}))
        return dict(X=np.array([x, y, z]), L=L, veces=veces, vistas=veces, voto=voto, an=an, al=an)
    C = cojines.seguidos(None, sofa, cams, [grupo(-0.6, 0.05, 0.6, 0.42, 0.9), grupo(-0.52, 0.02, 0.62, 0.40, 0.6), grupo(0.5, 0.05, 0.6, 0.40, 0.92), grupo(0.0, 0.2, 0.62, 0.70, 0.5), grupo(0.2, -1.6, 0.6, 0.4, 0.9)]); assert [round(q["u"], 1) for q in C] in ([-0.6, 0.5], [-0.5, 0.5]), [(q["u"], q["w"]) for q in C]      # el repetido, el respaldo ancho y el que está en otro sitio, fuera


def test_la_lampara_en_su_mueble_o_en_el_suelo():
    import cosas, lamparas_vistas as lv
    mueble = dict(cx=0.0, cy=0.0, sx=1.2, sy=0.45, yaw=0.0, z=0.76, de=1); suelo = dict(cx=0, cy=0, sx=6, sy=5, yaw=0.0, z=0.0, de="suelo"); S = [mueble, suelo]; q = lambda **k: dict(dict(x=0.3, y=0.05, zb=0.78, zt=1.45, an=0.4, veces=6, voto=0.9), **k)
    assert lv.sitio(q(), S, 2.6, [], cosas.local)[2:4] == (0.76, 1); r = lv.sitio(q(y=0.45), S, 2.6, [], cosas.local); assert r[3] == 1 and abs(r[1]) <= 0.225      # un palmo por detrás: se trae encima
    assert lv.sitio(q(x=2.0, y=1.5, zb=0.03, zt=1.6), S, 2.6, [], cosas.local)[3] == "suelo"; r = lv.sitio(q(x=2.0, y=1.5, zb=0.95, zt=1.6), S, 2.6, [], cosas.local); assert r[3] == "suelo" and r[4]      # tapada por el sofá
    assert lv.sitio(q(zb=1.9, zt=2.45), S, 2.6, [], cosas.local) is None and lv.sitio(q(x=2, y=2, zb=1.98, zt=2.26), S, 3.4, [], cosas.local) is None
    a = [dict(x=0.0, y=0.0, zb=0.0, zt=1.5, veces=9, voto=.9), dict(x=0.3, y=0.2, zb=0.65, zt=1.56, veces=7, voto=.97), dict(x=2.0, y=0.0, zb=0.0, zt=1.5, veces=3, voto=.9)]; assert len(lv.juntar(a)) == 2


def test_en_la_cama_los_libros_si_y_la_taza_no(monkeypatch):
    import cosas; from comun import CFG
    cams, D = casa(); monkeypatch.setattr(menudo, "mirar", lambda t, c: D); monkeypatch.setitem(CFG, "que_es", False); monkeypatch.setattr(cosas, "recorte", lambda c, q, X, tipo: dict(foto=np.zeros((30, 20, 3), np.uint8), lado=20, color=[120, 130, 140], mira=0.0))
    esc = _escena(); esc["objetos"] = [dict(id=4, tipo="cama", color=[230, 228, 220], cama=dict(alto_colchon=0.70), caja=dict(cx=0.0, cy=0.0, sx=1.9, sy=1.4, yaw=0.0, z0=0.0, z1=1.0))]; S = cosas.apoyos(esc); S = S[:-1] + cosas.camas(esc) + S[-1:]; assert S[0]["de"] == 4 and abs(S[0]["z"] - 0.732) < 1e-6
    C, aire = cosas.seguidas(T(), esc, cams, S, lambda *a: False); assert [q["tipo"] for q in C if S[q["apoyo"]]["de"] == 4] == ["libros"], (C, aire)      # la colcha hace bulto: 7 cm más arriba siguen estando en la cama
