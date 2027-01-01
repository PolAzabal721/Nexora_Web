"""(24 dic) Qué chimenea es. Todas se dibujaban igual: un mueble oscuro que sobresale con la foto pegada delante. La que tiene su marco (repisa, jambas y el hierro) queda bien así; pero la de obra es un hueco en la pared, con
su ladrillo, la viga de madera encima y casi siempre una estufa de hierro dentro."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
from comun import CFG

TIPO = {"estufa": ["a wood burning stove standing inside a fireplace opening", "a black iron wood stove with a glass door"], "marco": ["a fireplace with a mantelpiece surround", "a cast iron fireplace with an arched decorative insert", "a marble fireplace surround"],
        "hueco": ["an open brick fireplace with logs", "an empty brick fireplace opening in a wall"]}
FORMA = {"redonda": ["a cylindrical wood burning stove", "a round modern stove"], "cuadrada": ["a rectangular box shaped wood burning stove", "a traditional square cast iron stove with legs"]}
DENTRO = {"ladrillo": ["a fireplace opening with exposed brick walls inside"], "liso": ["a fireplace opening with plain plastered walls inside", "a fireplace with a black metal interior"]}


def en_el_saliente(D, L, alto):
    """(29 dic) la chimenea que tapaba la cama: ninguna foto la señalaba bastante, pero en el frente de su saliente, enderezado, se ve entera. D: lo que señala el detector [(qué, voto, u0, u1, v0, v1)], de 0 a 1. Las seis de verdad dan 0,40 o más; una vitrina, una butaca o una cortina, 0,31 como mucho → el recuadro, o None"""
    C = [(p, u0 * L, u1 * L, z0 * alto, z1 * alto) for k, p, u0, u1, z0, z1 in D if k.strip() == "fireplace" and p >= 0.36]; C = [c for c in C if 0.7 < c[2] - c[1] < 2.2 and 0.6 < c[4] < 1.7 and c[3] < 0.35]
    if not C: return None
    p, u0, u1, z0, z1 = max(C, key=lambda c: (c[2] - c[1]) * (c[4] - c[3])); return dict(u0=round(max(0.0, u0), 3), u1=round(min(L, u1), 3), z0=round(z0, 3), z1=round(z1, 3), voto=0.6, lleno=1.0)


def viga(im, vista, px, q, pared, alta=0.34):
    """la repisa de encima del hueco, buscada en la pared enderezada (im, px por metro, fila 0 arriba): una franja seguida de otro color que la pared, de 6 a 34 cm de alto → dict(u0, u1, z0, z1, color) o None"""
    h, w = vista.shape; f = im.astype(np.float32); d = np.abs(f - np.asarray(pared, np.float32)).max(2); L = q["u1"] - q["u0"]; fila = lambda z: int(np.clip(h - z * px, 0, h - 1)); c0, c1 = max(0, int((q["u0"] + 0.12 * L) * px)), min(w, int((q["u1"] - 0.12 * L) * px)); t, b = fila(q["z1"] + 0.45), fila(max(0.4, q["z1"] - 0.30))
    if c1 - c0 < 0.3 * px or b - t < 0.2 * px: return None
    v = vista[t:b, c0:c1]; s = np.array([np.median(d[t + i, c0:c1][v[i]]) if v[i].mean() > 0.6 else np.nan for i in range(b - t)]); o = s > 26; l, n = ndimage.label(np.nan_to_num(o)); me = None
    for k in range(1, n + 1):
        I = np.where(l == k)[0]; al = len(I) / px; m = np.median(f[t + I[0] + 2:t + I[-1] - 1, c0:c1].reshape(-1, 3), 0) if len(I) > 5 else None
        if m is None or not 0.06 < al < alta or I[0] == 0 or m.max() < 45: continue      # lo negro es la boca del hueco
        co = np.array([np.median(d[t + I[0] + 2:t + I[-1] - 1, x]) for x in range(w)]) > 22; x0 = (c0 + c1) // 2; a = x0
        while a > 0 and co[max(0, a - int(0.03 * px)):a].any(): a -= 1
        e = x0
        while e < w - 1 and co[e:e + int(0.03 * px) + 1].any(): e += 1
        if (e - a) / px > 0.75 * L and (me is None or al > me["z1"] - me["z0"]): me = dict(u0=a / px, u1=e / px, z0=(h - t - I[-1] - 1) / px, z1=(h - t - I[0]) / px, color=[int(x) for x in m])
    if me: me["u0"], me["u1"] = max(me["u0"], q["u0"] - 0.45), min(me["u1"], q["u1"] + 0.45)
    return me


def hondo(X, a, eu, nor, q):
    """cuánto se mete en el muro, por los puntos medidos detrás de la pared → metros (0 si no se mete)"""
    d, u = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu; m = (u > q["u0"] + 0.06) & (u < q["u1"] - 0.06) & (X[:, 2] > 0.08) & (X[:, 2] < q["z1"] - 0.08) & (d < 0.12) & (d > -1.0)
    return 0.0 if m.sum() < 60 else float(np.clip(-np.percentile(d[m], 12), 0.0, 0.6)) if (d[m] < -0.10).mean() > 0.22 else 0.0


def boca(X, a, eu, nor, q, paso=0.06):
    """(30 dic) una chimenea antigua, de las de sentarse dentro (2,05 × 1,85 m), no salía: se pedía menos de 1,70 de alto. Si en ese trozo el muro se mete 25 cm o más, es una de verdad, y por dónde se mete es la boca → (u0, u1, z1) o None"""
    d, u, z = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu, X[:, 2]; m = (u > q["u0"]) & (u < q["u1"]) & (z > 0.05) & (z < q["z1"]) & (d > -1.3) & (d < 0.10); n, k = int((q["u1"] - q["u0"]) / paso), int(q["z1"] / paso)
    if m.sum() < 400 or n < 8: return None
    i, j = np.minimum(((u[m] - q["u0"]) / paso).astype(int), n - 1), np.minimum((z[m] / paso).astype(int), k - 1); T, F = np.zeros((k, n)), np.zeros((k, n)); np.add.at(T, (j, i), 1); np.add.at(F, (j, i), d[m] < -0.25); M = ndimage.binary_closing(np.pad((T > 3) & (F > 0.42 * T), 12), np.ones((3, 11)))[12:-12, 12:-12]; L, c = ndimage.label(M)
    if not c: return None
    s = ndimage.find_objects(L)[int(np.argmax(np.bincount(L.ravel())[1:]))]; Z = L[s] > 0; C = np.where(Z.mean(0) > 0.3)[0]; R = np.where(Z.mean(1) > 0.35)[0]
    if len(C) < 6 or len(R) < 6: return None
    u0, u1, z1 = q["u0"] + (s[1].start + C[0]) * paso, q["u0"] + (s[1].start + C[-1] + 1) * paso, (s[0].start + R[-1] + 1) * paso; return (float(u0), float(u1), float(z1)) if u1 - u0 > 0.5 and 0.6 < z1 < 1.8 and s[0].start * paso < 0.7 else None


def viga_que_sale(X, a, eu, nor, q, b, paso=0.03):
    """la viga vieja de encima de la boca sale del muro más de 8 cm: la foto enderezada la borra, pero los puntos la ven. b: la boca → dict(u0, u1, z0, z1, sale) o None"""
    d, u, z = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu, X[:, 2]; k0 = (u > b[0]) & (u < b[1]) & (d > -0.2) & (d < 0.45); Z = np.arange(b[2] - 0.12, b[2] + 0.75, paso); S = []
    for z0 in Z:
        m = k0 & (z > z0) & (z < z0 + paso); S.append(m.sum() > 25 and np.median(d[m]) > 0.08)
    l, n = ndimage.label(ndimage.binary_closing(np.pad(S, 2), iterations=1)[2:-2])
    for k in range(1, n + 1):
        I = np.where(l == k)[0]; z0, z1 = Z[I[0]], Z[I[-1]] + paso
        if not 0.09 < z1 - z0 < 0.5: continue
        m = (z > z0 + 0.02) & (z < z1 - 0.02) & (d > 0.08) & (d < 0.45); sale = float(np.median(d[m & (u > b[0]) & (u < b[1])])); U = np.arange(b[0] - 0.75, b[1] + 0.75, 0.05); T = np.array([(m & (u >= x) & (u < x + 0.05) & (np.abs(d - sale) < 0.07)).sum() > 6 for x in U]); T = ndimage.binary_closing(np.pad(T, 4), iterations=2)[4:-4]; e, c = ndimage.label(T); i = e[len(U) // 2]
        if i and (e == i).sum() * 0.05 > 0.8 * (b[1] - b[0]): J = np.where(e == i)[0]; return dict(u0=round(float(U[J[0]]), 3), u1=round(float(U[J[-1]] + 0.05), 3), z0=round(float(z0), 3), z1=round(float(z1), 3), sale=round(sale, 3))
    return None


def color_de_viga(cams, a, eu, nor, v):
    """el color de la viga, enderezada donde está de verdad (fuera del muro)"""
    import geometria as g
    im, c = g.textura_nitida(cams, np.array([*(a + eu * v["u0"] + nor * v["sale"]), v["z0"]]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), v["u1"] - v["u0"], v["z1"] - v["z0"], normal=np.array([*nor, 0.0]), px_m=200, max_cams=6); M = g.ULTIMA_MASCARA
    if M.mean() < 0.3: return [95, 68, 42]
    k = np.percentile(im[M], 55, axis=0); return [int(x) for x in k * max(1.0, 95 / max(20.0, k.max()))]      # a la sombra sale casi negra, y un marrón tan oscuro se dibuja granate


def jambas_de_piedra(im, vista, px, b):
    """hasta dónde llega la piedra a cada lado de la boca. Se compara el tono (no la luz, que ahí cambia mucho) con el de la pared de 35 a 55 cm más allá → (u0, u1)"""
    H, W = vista.shape; z = slice(max(0, int(H - 0.85 * b[2] * px)), max(1, int(H - 0.35 * b[2] * px))); l = np.log(im[z].astype(np.float32) + 12); l -= l.mean(2, keepdims=True); an = max(2, int(0.025 * px)); R = []
    def tono(k0, k1):
        k0, k1 = max(0, min(k0, k1)), min(W, max(k0, k1)); m = vista[z, k0:k1]; return np.median(l[:, k0:k1][m], 0) if m.sum() > 30 else None
    LA = ((int(b[0] * px), -1), (int(b[1] * px), 1)); O = [o for o in (tono(x + p * int(0.35 * px), x + p * int(0.55 * px)) for x, p in LA) if o is not None]      # a un lado puede haber un cabecero marrón como la piedra: vale la que más se aparte de ella
    for x, p in LA:
        e = tono(x + p * int(0.05 * px), x + p * int(0.13 * px)); o = max(O, key=lambda o: np.abs(o - e).max()) if O and e is not None else None; n = int(0.04 * px)
        while o is not None and n < 0.5 * px:
            c = tono(x + p * n, x + p * (n + an))
            if c is None or np.abs(c - o).max() < 0.08: break
            n += an
        R.append(n / px if o is not None and n > 0.07 * px else 0.0)
    return b[0] - R[0], b[1] + R[1]


def hundido(X, a, eu, nor, L, paso=0.1):
    """¿el muro se mete 25 cm o más, por abajo, en medio metro seguido o más? Solo ahí merece la pena preguntar por una chimenea grande"""
    d, u, z = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu, X[:, 2]; m = (u > 0) & (u < L) & (z > 0.1) & (z < 1.4) & (d > -1.3) & (d < 0.15); n = max(1, int(L / paso))
    if m.sum() < 400: return False
    i = np.minimum((u[m] / paso).astype(int), n - 1); T = np.bincount(i, minlength=n); F = np.bincount(i, weights=(d[m] < -0.25), minlength=n); l, k = ndimage.label(ndimage.binary_closing(np.pad((T > 20) & (F > 0.35 * T), 3), iterations=2)[3:-3]); return k > 0 and max(np.bincount(l)[1:]) * paso >= 0.5


VERLA = {"chimenea": ["a fireplace with a mantelpiece", "a stone fireplace with a wood burning stove", "an open fireplace in a wall"], "mueble": ["a cabinet or shelves in an alcove", "a sofa against a wall", "a bed", "a desk with things on it"],
         "paso": ["an open doorway to another room", "a window with a radiator below", "a kitchen counter with appliances", "a plain wall"]}


def hundidos(X, a, eu, nor, L, paso=0.1):
    """por dónde se mete el muro 25 cm o más, por abajo → [(u0, u1)]"""
    d, u, z = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu, X[:, 2]; m = (u > 0) & (u < L) & (z > 0.1) & (z < 1.4) & (d > -1.3) & (d < 0.15); n = max(1, int(L / paso))
    if m.sum() < 400: return []
    i = np.minimum((u[m] / paso).astype(int), n - 1); T = np.bincount(i, minlength=n); F = np.bincount(i, weights=(d[m] < -0.25), minlength=n); l, k = ndimage.label(ndimage.binary_closing(np.pad((T > 20) & (F > 0.35 * T), 3), iterations=2)[3:-3]); R = [np.where(l == j)[0] for j in range(1, k + 1)]
    return [(float(r[0] * paso), float((r[-1] + 1) * paso)) for r in R if len(r) * paso >= 0.5 and len(r) * paso < 2.2]


def por_fotos(X, a, eu, nor, L, cams, recorte, detectar, notas=None):
    """(1 ene) la de piedra de 44358306 daba 0,30 en la pared enderezada, como las falsas. En las fotos tal cual, mirando justo donde el muro se hunde, da 0,99; puertas, sofás y cristaleras, 0,05 como mucho → la chimenea, con su recuadro, o None"""
    import plantas, verificador
    me = None
    for u0, u1 in hundidos(X, a, eu, nor, L):
        c = np.asarray(a) + np.asarray(eu) * (u0 + u1) / 2; o = dict(tipo="otro", caja=dict(cx=float(c[0]), cy=float(c[1]), sx=u1 - u0 + 0.5, sy=0.5, yaw=float(math.atan2(eu[1], eu[0])), z0=0.0, z1=1.5))
        F = [f[0] for f in verificador.recortes(cams, o, X, n=4)] if notas is None else [1, 1]
        if len(F) < 2: continue
        v = plantas._notas(verificador._siglip(), F, VERLA)["chimenea"] if notas is None else notas
        if v >= 0.7 and (me is None or v > me[0]): me = (v, u0, u1)
    if not me: return None
    v, u0, u1 = me; A, B = max(0.0, u0 - 0.7), min(L, u1 + 0.7); im, vi = recorte(dict(u0=A, u1=B, z0=0.0, z1=1.9), px=300); C = [(s, A + p * (B - A), A + q * (B - A), z1 * 1.9) for k, s, p, q, z0, z1 in detectar(Image.fromarray(im), ("fireplace. mantelpiece.",)) if k.strip() == "fireplace" and z0 * 1.9 < 0.45] if vi > 0.4 else []
    C = [c for c in C if c[1] < u0 + 0.15 and c[2] > u1 - 0.15 and 0.7 < c[2] - c[1] < 2.2 and 0.8 < c[3] < 1.7]
    if C: _, p, q, z = max(C)
    elif v < 0.95: return None                                                # se ve una en la foto, pero puede estar al lado del hueco (44796744)
    else: b = boca(X, a, eu, nor, dict(u0=u0, u1=u1, z1=1.5)); p, q, z = max(0.0, u0 - 0.25), min(L, u1 + 0.25), min(1.6, max(1.0, (b[2] if b else 0.9) + 0.25))      # no se recorta bien: el hueco medido y su marco
    return dict(u0=round(p, 3), u1=round(q, 3), z0=0.0, z1=round(z, 3), voto=0.6, lleno=1.0, nota=round(float(v), 2))


def preguntar(im, L, H, detectar):
    """(30 dic) buscando nueve cosas a la vez, una chimenea antigua se quedaba sin votos; preguntando solo por ella, 0,30-0,39 → candidatas como las de las paredes"""
    return [dict(u0=max(0.0, a * L), u1=min(L, b * L), z0=c * H, z1=d * H, voto=float(s), lleno=1.0) for k, s, a, b, c, d in detectar(Image.fromarray(np.ascontiguousarray(im)), ("fireplace.",)) if "fireplace" in k and s >= 0.28 and (b - a) * (d - c) < 0.8]


def grande(q, X, a, eu, nor):
    """¿una más grande de lo normal, con su boca medida? Le pone q["boca"] y q["jambas"] → True/False"""
    if q["voto"] < 0.28 or not (0.9 < q["u1"] - q["u0"] < 3.0 and 0.9 < q["z1"] < 2.2) or q["z0"] > 0.35: return False
    b = boca(X, a, eu, nor, q)
    if b is None: return False
    v = viga_que_sale(X, a, eu, nor, q, b)                                    # un hueco cualquiera del muro no lleva encima una viga que sale: con ella basta menos nota
    if v is None and q["voto"] < 0.42: return False
    if v: q["viga"] = v
    b = (b[0], b[1], min(b[2], v["z0"])) if v else b; q["boca"] = [round(x, 3) for x in b]; q["jambas"] = [round(float(q["u0"]), 3), round(float(q["u1"]), 3), round(float(q["z1"]), 3)]; q["foto_de"] = list(q["jambas"]); return True


def mirar(t, q, crop, im, vista, px, pared, X, a, eu, nor, detectar, notas=None):
    """q: la chimenea encontrada (u0, u1, z1); crop: su foto enderezada; im, vista, px: la pared entera. Si es de obra, le pone q["hueco"], q["fondo"], q["viga"], q["estufa"] y q["ladrillo"]"""
    if notas is None:
        import verificador, plantas
        M = verificador._siglip(); notas = lambda D: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(crop))], D)
    p = notas(TIPO); k = max(p, key=p.get); f = hondo(X, a, eu, nor, q); t.log("  chimenea: " + ", ".join(f"{n} {v:.2f}" for n, v in sorted(p.items(), key=lambda q: -q[1])) + f"; se mete {f:.2f} m")
    if q.get("boca"):                                                         # (30 dic) la boca, de los puntos; el recuadro llevaba también las jambas y la viga
        if k == "marco": k = "estufa" if p.get("estufa", 0) > 0.35 else next((n for n in p if n not in ("marco", "estufa")), "hueco")
        q["u0"], q["u1"], q["z1"] = q["boca"]; f = hondo(X, a, eu, nor, q); c0, c1 = q["jambas"][:2]; h_, w_ = crop.shape[:2]; crop = crop[max(0, int(h_ * (1 - q["z1"] / q["jambas"][2]))):, int(w_ * (q["u0"] - c0) / (c1 - c0)):max(1, int(w_ * (q["u1"] - c0) / (c1 - c0)))]
    elif k == "marco" or p[k] < 0.5 or f < 0.08 and p[k] < 0.8: return None
    q["hueco"] = True; q["fondo"] = round(max(0.28, min(0.65 if q.get("boca") else 0.5, f)), 2); v = None if q.get("viga") else viga(im, vista, px, q, pared, 0.46 if q.get("boca") else 0.34)
    if v:
        q["viga"] = v
        if v["z0"] < q["z1"]: q["z1"] = max(0.5, v["z0"] - 0.03)              # el recuadro cogía también la viga
        t.log(f"  viga de {v['u1'] - v['u0']:.2f} × {v['z1'] - v['z0']:.2f} m a {v['z0']:.2f} del suelo, color {v['color']}")
    if q.get("boca"):
        j = jambas_de_piedra(im, vista, px, q["boca"]); q["jambas"][:2] = [round(float(x), 3) for x in j]; t.log(f"  de obra, con jambas de {q['boca'][0] - j[0]:.2f} y {j[1] - q['boca'][1]:.2f} m" + (f" y una viga de {q['viga']['u1'] - q['viga']['u0']:.2f} × {q['viga']['z1'] - q['viga']['z0']:.2f} m que sale {q['viga']['sale']:.2f}" if q.get("viga") else ""))
    h, w = crop.shape[:2]; W, H = q["u1"] - q["u0"], q["z1"]; es = None
    if q.get("boca"):                                                         # (30 dic) una cajonera de espejo metida en la boca se tomaba por una estufa
        D = detectar(Image.fromarray(np.ascontiguousarray(crop)), ("wood stove.", "chest of drawers.")); m = lambda c: max([x[1] for x in D if c in x[0]] or [0]); t.log(f"  dentro: estufa {m('stove'):.2f}, cajonera {m('drawers'):.2f}")
        k = "estufa" if m("stove") >= (0.3 if k == "estufa" else 0.42) and m("stove") >= m("drawers") else "hueco"
        if q.get("losa") and min(q["losa"]["color"]) > 243: q["losa"]["color"] = [150, 146, 138]      # quemada por el sol de la puerta: blanca no es; una piedra corriente
    if k == "estufa":
        for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(np.ascontiguousarray(crop)), ("wood stove.",)):
            if s > 0.3 and 0.18 < u1 - u0 < 0.8 and v1 - v0 > 0.4 and v0 < 0.25 and (es is None or s > es[0]): es = (s, u0, u1, v1)
        if es is None and q.get("boca"):                                      # vista a medias: se le da un ancho corriente y se deja quieto el borde que sí se ve
            m_ = max((x for x in detectar(Image.fromarray(np.ascontiguousarray(crop)), ("wood stove.",)) if x[1] > 0.5 and x[4] < 0.35), key=lambda x: x[1], default=None)
            if m_: vi = vista[max(0, int(vista.shape[0] - q["z1"] * px)):, int(q["u0"] * px):int(q["u1"] * px)].mean(0); c_ = int((m_[2] + m_[3]) / 2 * len(vi)); a_ = min(0.6, 0.6 * W) / W; iz = vi[:max(1, c_)].mean() < vi[min(len(vi) - 1, c_):].mean(); es = (m_[1], *((m_[3] - a_, m_[3]) if iz else (m_[2], m_[2] + a_)), m_[5])
        _, u0, u1, v1 = es or (0, 0.30, 0.70, 0.80); fo = notas(FORMA); r = max(fo, key=fo.get); an = float(np.clip((u1 - u0) * W, 0.34, min(0.75, 0.8 * W))); q["estufa"] = dict(u=round(q["u0"] + (u0 + u1) / 2 * W, 3), an=round(an, 3), al=round(float(np.clip(v1 * H, 0.42, H - 0.06)), 3), forma=r); t.log(f"  estufa {r} ({fo[r]:.2f}) de {an:.2f} × {q['estufa']['al']:.2f} m")
    d = notas(DENTRO); z = np.asarray(crop).astype(np.float32); m = np.ones((h, w), bool); m[int(0.62 * h):] = False
    if es: m[:, int(es[1] * w):int(es[2] * w)] = False
    c = np.percentile(z[m], 62, axis=0) if m.sum() > 400 else np.array([110, 84, 66.0]); q["ladrillo"] = bool(d["ladrillo"] > 0.5); c = np.clip(c * max(1.0, (80 if q.get("boca") else 104) / max(30.0, c.mean())), 0, 225); q["color_dentro"] = [int(x) for x in c]; t.log(f"  por dentro, {'ladrillo' if q['ladrillo'] else 'liso'} ({d['ladrillo']:.2f}) {q['color_dentro']}"); return k


MUEBLE = {"madera": ["a varnished dark wood fireplace surround", "an oak fireplace mantelpiece"], "pintada": ["a white painted fireplace surround", "a cream painted wooden mantelpiece"], "marmol": ["a marble fireplace surround"], "piedra": ["a carved stone fireplace surround"], "ladrillo": ["a brick fireplace surround", "a fireplace in a brick chimney breast"],
          "hierro": ["a black cast iron victorian fireplace", "a cast iron fireplace surround with an arched opening and a grate"]}      # (26 dic) una de hierro negro se dibujaba como un mueble de madera marrón
ARCO = {"si": ["a fireplace with an arched opening", "a cast iron fireplace with a rounded arch insert"], "no": ["a fireplace with a square opening", "a fireplace with a rectangular opening"]}
LOSA = {"azulejos": ["a fireplace hearth covered with small square tiles", "a tiled floor in front of a fireplace"], "lisa": ["a plain stone slab in front of a fireplace", "a fireplace hearth made of one piece of slate"], "suelo": ["a wooden floor in front of a fireplace"]}
MENSULA = {"si": ["a fireplace mantelpiece with carved scroll corbels under the shelf"], "no": ["a plain fireplace mantelpiece with straight legs", "a simple fireplace surround with panelled legs"]}


def desigual(im, px, f, h):
    """f, h: (nota, u0, u1, z0, z1) del mueble y del hogar → cuánto cambia el material del mueble entre lo que toca al hogar y lo de fuera, en jambas y dintel (en logaritmos): si cambia mucho, el hogar es más grande y lleva alrededor su losa de piedra o sus azulejos"""
    H = im.shape[0]; D = []
    def color(a0, a1, b0, b1):
        z = im[max(0, int(H - b1 * px)):max(1, int(H - b0 * px)), max(0, int(a0 * px)):max(1, int(a1 * px))].reshape(-1, 3).astype(float); return np.log(np.median(z, 0) + 12) if len(z) > 60 else None
    for a, b, tumbada in ((f[1] + 0.02, h[1] - 0.01, False), (h[2] + 0.01, f[2] - 0.02, False), (h[4] + 0.02, f[4] - 0.07, True)):
        if b - a < 0.08: continue
        m = (a + b) / 2; T = [(h[1] + 0.03, h[2] - 0.03, *k) if tumbada else (*k, 0.2, h[4] - 0.03) for k in ((a, m), (m, b))]; c = [color(*k) for k in T]
        if c[0] is not None and c[1] is not None: D.append(float(np.abs(c[0] - c[1]).max()))
    return max(D) if D else 0.0


def recuadros(D, u0, an, alto, q, im=None, px=1.0):
    """(25 dic) D: lo que señala el detector en un recorte de la pared que empieza en u0 y mide an × alto, (etiqueta, nota, a0, a1, b0, b1); q: la chimenea encontrada. Casi todas son un mueble (jambas, dintel y repisa) con el hogar dentro, y según la foto se señalaba uno u otro
    → (mueble, hogar, por dónde empieza la repisa o None), cada uno (u0, u1, z0, z1), o None"""
    C = [(s, u0 + a * an, u0 + b * an, c * alto, d * alto) for _, s, a, b, c, d in D]; G = []; ar = lambda b: max(0.0, b[1] - b[0]) * max(0.0, b[3] - b[2]); en = lambda a, b: ar((max(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), min(a[3], b[3])))
    for c in sorted(C, reverse=True):
        g = next((g for g in G if en(g[0][1:], c[1:]) / max(1e-6, ar(g[0][1:]) + ar(c[1:]) - en(g[0][1:], c[1:])) > 0.86), None)
        if g is not None: g.append(c)
        else: G.append([c])
    M = [(sum(x[0] for x in g), *np.average(np.array([x[1:] for x in g]), 0, weights=[x[0] for x in g])) for g in G]
    F = [m for m in M if m[0] > 0.55 and 0.85 < m[2] - m[1] < 2.6 and 0.8 < m[4] < 1.8 and m[3] < 0.16 and m[1] < q["u0"] + 0.18 and m[2] > q["u1"] - 0.18]
    R = lambda f: [m for m in M if m[2] - m[1] > 0.7 * (f[2] - f[1]) and abs(m[4] - f[4]) < 0.05 and 0.03 < m[4] - m[3] < 0.26]; me = None
    for f in F:                                                               # cada mueble posible con cada hogar posible: vale más si acaba donde se vio la repisa o donde ya se había señalado la chimenea (con los candelabros de encima parecía más alta)
        W = f[2] - f[1]; p_ = 0.4 * bool(R(f)) + 0.5 * (abs(f[4] - q["z1"]) < 0.06)
        for m in M:
            if m is f or not (m[0] > 0.5 and m[1] > f[1] + 0.03 and m[2] < f[2] - 0.015 and max(m[1] - f[1], f[2] - m[2]) > 0.06 and 0.34 * W < m[2] - m[1] < 0.93 * W and 0.10 < f[4] - m[4] < 0.75 and m[4] > 0.45 and m[3] < 0.4): continue
            n = f[0] + m[0] + p_ - (1.2 * max(0.0, desigual(im, px, f, m) - 0.25) if im is not None else 0.0)
            if me is None or n > me[0]: me = (n, f, m)
    if me is None: return None
    _, f, h = me; r = R(f); return tuple(float(v) for v in f[1:]), tuple(float(v) for v in h[1:]), float(max(r, key=lambda m: m[0])[3]) if r else None


def mueble(t, q, im, vista, px, pared, liso, X, a, eu, nor, detectar, notas=None):
    """(25 dic) el mueble de la chimenea, con su relieve: q["mueble"] = dict(u0, u1, z1, h0, h1, hz, repisa, vuelo, saca, que, color, color_repisa, mensula). im, vista, px: la pared entera enderezada; pared: su color en la foto; liso: el que lleva puesto (o None)"""
    h, w = vista.shape; L, H = w / px, h / px; u0, u1, z1 = max(0.0, q["u0"] - 0.7), min(L, q["u1"] + 0.7), min(H, q["z1"] + 0.7); c = np.ascontiguousarray(im[int(h - z1 * px):h, int(u0 * px):int(u1 * px)])
    if min(c.shape[:2]) < 60: return None
    r = recuadros(detectar(Image.fromarray(c), ("fireplace mantel.", "fireplace surround.", "fireplace insert.", "fireplace. fireplace mantel. mantelpiece.", "cast iron fireplace insert.")), u0, u1 - u0, z1, q, im, px)
    if not r: t.log("  chimenea: no se distingue el mueble del hogar"); return None
    f, g_, rz = r; I = lambda a0, a1, b0, b1: (slice(max(0, int(h - b1 * px)), max(1, int(h - b0 * px))), slice(max(0, int(a0 * px)), max(1, int(a1 * px)))); al = f[3] - g_[3]; col = []
    for a0, a1, b0, b1 in ((f[0] + 0.02, g_[0] - 0.02, 0.18, g_[3] - 0.03), (g_[1] + 0.02, f[1] - 0.02, 0.18, g_[3] - 0.03), (g_[0], g_[1], g_[3] + 0.04, f[3] - 0.08)):      # las jambas y el dintel
        if a1 - a0 < 0.02 or b1 - b0 < 0.02: continue
        z, v = im[I(a0, a1, b0, b1)], vista[I(a0, a1, b0, b1)]
        if v.sum() > 60: z = z[v].astype(float); l = z.mean(1); col.append((np.median(z[l >= np.percentile(l, 30)], 0), v.sum()))
    if not col: return None
    C = np.average(np.array([c_ for c_, _ in col]), 0, weights=[n for _, n in col]); z, v = im[I(f[0] + 0.05, f[1] - 0.05, f[3] - 0.055, f[3] - 0.012)], vista[I(f[0] + 0.05, f[1] - 0.05, f[3] - 0.055, f[3] - 0.012)]; R = np.median(z[v], 0) if v.sum() > 80 else C
    if notas is None:
        import verificador, plantas
        M = verificador._siglip(); notas = lambda D, I_: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(I_))], D)
    fo = im[I(max(0, f[0] - 0.05), min(L, f[1] + 0.05), 0, min(H, f[3] + 0.08))]; p = notas(MUEBLE, fo); que = max(p, key=p.get); me = notas(MENSULA, fo)["si"]; su = (C.max() - C.min()) / max(1.0, C.max())
    arco = None
    if CFG.get("chimenea_hierro", True):
        n_ = {k: v for k, v in p.items() if k != "hierro"}; ot = max(n_, key=n_.get); ar_ = notas(ARCO, im[I(max(0, f[0] - 0.02), min(L, f[1] + 0.02), 0, min(H, f[3] + 0.02))])["si"]; C2 = de_hierro(im, vista, I, f, g_, pared)
        if que == "hierro" and not (C2 is not None and (ar_ > 0.5 or p["hierro"] > 0.6)) or que != "hierro" and C2 is not None and ar_ > 0.75 and p["hierro"] > 0.25: que = ot if que == "hierro" else "hierro"      # oscura de verdad (la pintada de blanco sigue siendo un mueble) y con la boca en arco
        if que == "hierro": arco = bool(ar_ > 0.5); C = R = C2; su = (C.max() - C.min()) / max(1.0, C.max())
        t.log(f"  chimenea: de hierro {p['hierro']:.2f}, boca en arco {ar_:.2f}" + (f", lo oscuro {[int(v) for v in C2]}" if C2 is not None else ", no es oscura"))
    if que in ("pintada", "marmol", "piedra") and C.mean() < 90 or que == "pintada" and su > 0.55: que = "madera" if su > 0.22 else "piedra"
    if que == "madera" and C.mean() > 185 and su < 0.28: que = "pintada"
    d, u = (X[:, :2] - a) @ nor, (X[:, :2] - a) @ eu; z = X[:, 2]; ja = ((u > f[0] + 0.02) & (u < g_[0] - 0.02) | (u > g_[1] + 0.02) & (u < f[1] - 0.02)) & (z > 0.2) & (z < g_[3]) | (u > g_[0]) & (u < g_[1]) & (z > g_[3] + 0.05) & (z < f[3] - 0.09); ja &= (d > -0.05) & (d < 0.5)
    vu = float(np.clip(np.median(d[ja]), 0.03, 0.34)) if ja.sum() > 60 else 0.09; re = (u > f[0]) & (u < f[1]) & (np.abs(z - f[3] + 0.02) < 0.045) & (d > 0.02) & (d < 0.55); sa = float(np.clip(np.percentile(d[re], 90), vu + 0.03, vu + 0.17)) if re.sum() > 50 else vu + 0.08
    def luz(x):                                                               # con la luz de su pared: lo que cambia el color de esa pared entre la foto y lo que lleva puesto
        x = np.asarray(x, float); k = np.clip(np.asarray(liso, float) / np.maximum(np.asarray(pared, float), 20), 0.7, 1.6) if liso is not None and min(pared) > 60 else np.full(3, 1.0); return np.clip(x * k, 4, 246)
    C, R = luz(C), luz(R)
    if que == "pintada": m = C.max(); C = C * (max(m, 226) / m); C = C.mean() + (C - C.mean()) * 0.75; C[1] = max(C[1], C[2] + 0.55 * (C[0] - C[2])); C = np.array([236.0, 232.0, 224.0]) if (C.max() - C.min()) / C.max() < 0.08 else C
    if que == "hierro": C = np.clip(C * min(1.0, 58.0 / max(1.0, C.mean())), 20, 80)      # lo que se ve más claro es el brillo de la ventana
    if que not in ("ladrillo", "piedra") or np.abs(R - C).mean() < 26: R = C   # (la de obra lleva una viga o una losa de otro color; en las demás es un brillo)
    q["mueble"] = dict(u0=round(f[0], 3), u1=round(f[1], 3), z1=round(f[3], 3), h0=round(g_[0], 3), h1=round(g_[1], 3), hz=round(g_[3], 3), repisa=round(float(np.clip(f[3] - rz, 0.03, 0.11)) if rz else 0.045, 3), vuelo=round(vu, 3), saca=round(sa, 3), que=que, color=[int(x) for x in C], color_repisa=[int(x) for x in R], mensula=bool(me > 0.5 and al > 0.2))
    if arco is not None: q["mueble"].update(arco=arco, mensula=False)
    t.log(f"  chimenea: mueble de {f[1] - f[0]:.2f} × {f[3]:.2f} m, {que} ({p[que]:.2f}) {q['mueble']['color']}" + (f", repisa {q['mueble']['color_repisa']}" if R is not C else "") + f", sale {100 * vu:.0f} cm y la repisa {100 * sa:.0f}{', con ménsulas' if q['mueble']['mensula'] else ''} ({me:.2f}); hogar de {g_[1] - g_[0]:.2f} × {g_[3]:.2f} m"); return q["mueble"]


def de_hierro(im, vista, I, f, g_, pared):
    """el color de lo oscuro del mueble (jambas y dintel), si de verdad casi todo lo es: el recuadro puede coger un trozo de pared a los lados → [r, g, b] o None"""
    Z = [(f[0] + 0.02, g_[0] + 0.03, 0.12, f[3] - 0.03), (g_[1] - 0.03, f[1] - 0.02, 0.12, f[3] - 0.03), (g_[0], g_[1], g_[3], f[3] - 0.03)]; z = [im[I(*k)][vista[I(*k)]] for k in Z if k[1] - k[0] > 0.02 and k[3] - k[2] > 0.02]; z = np.concatenate(z).astype(float) if z else np.zeros((0, 3))
    if len(z) < 200: return None
    l = z.mean(1); pa = max(60.0, float(np.mean(pared))); o = l < 0.50 * pa; cl = l > 0.75 * pa; return np.median(z[o], 0) if o.mean() > 0.40 and o.sum() > 1.2 * cl.sum() else None


def losa(t, q, cams, a, eu, nor, notas=None):
    """(26 dic) ¿la losa de delante del fuego es de azulejos? Con su medida, sacada de cómo se repite la junta → q["losa"]["baldosas"] y ["junta"]"""
    import geometria as g, azulejo_fotos
    lo, px, W = q["losa"], 420, q["u1"] - q["u0"] + 0.06; F = lo["fondo"]; ej = np.array([*eu, 0.0]), np.array([*(-nor), 0.0]); P = []; im = None
    for k in (0, 1, 2):                                                       # fotos distintas: lo que se repite en todas es la junta
        C_ = cams[k::3] if len(cams) > 30 else cams; z, v = g.textura_nitida(C_, np.array([*(a + eu * (q["u0"] - 0.03) + nor * F), lo["alto"]]), *ej, W, F - 0.12, normal=np.array([0, 0, 1.0]), px_m=px, max_cams=2)
        if v > 0.35: P.append((z, g.ULTIMA_MASCARA.copy())); im = z if im is None else im
        if len(cams) <= 30: break
    if not P: return
    if notas is None:
        import verificador, plantas
        M = verificador._siglip(); notas = lambda D: plantas._notas(M, [Image.fromarray(np.ascontiguousarray(z)) for z, _ in P], D)
    n = notas(LOSA); C_ = [azulejo_fotos.se_repite([p_], px, 0.05, min(0.32, 0.8 * (F - 0.12))) for p_ in P]; C_ = [(x, y, s) for x, y, s in C_ if x and y and abs(x - y) < 0.25 * max(x, y) and s > 0.09]      # cada foto por su cuenta: sumadas, salía la mitad de la pieza
    x, y, s = (float(np.median([c[k] for c in C_])) for k in range(3)) if C_ else (None, None, 0.0); t.log(f"  losa: azulejos {n['azulejos']:.2f}, lisa {n['lisa']:.2f}; " + (f"la junta se repite cada {x:.3f} × {y:.3f} m ({s:.2f}, {len(C_)} fotos)" if C_ else "sin juntas que se repitan"))
    if not (n["azulejos"] >= 0.5 or C_ and n["azulejos"] > 0.12 and (len(C_) > 1 or s > 0.15)): return
    b = (x + y) / 2 if C_ else 0.15; lo["baldosas"] = round(float(np.clip(b, 0.07, 0.32)), 3); z, m = P[0]; l = z.mean(2); d = l - ndimage.median_filter(l, int(0.03 * px) | 1); cl = m & (d > np.percentile(d[m], 97)); os_ = m & (d < np.percentile(d[m], 3))
    jc, jo = (np.median(z[k], 0) if k.sum() > 30 else None for k in (cl, os_)); ba = np.median(z[m], 0); j = max((v for v in (jc, jo) if v is not None), key=lambda v: abs(v.mean() - ba.mean()), default=None)
    if j is not None: lo["junta"] = [int(v) for v in np.clip(j, 20, 235)]


def del_hogar(paredes, x, y, q):
    """(26 dic) ¿es una parte de la chimenea y no una cosa? El panel de azulejos de un lado del hogar salía como un cuadro de pie apoyado delante, y el cestillo de hierro de la lumbre, como una caja negra. q: dict(tipo, an, al)"""
    for w in paredes:
        a = np.array(w["a"], float); e = np.array(w["b"], float) - a; e = e / max(1e-6, float(np.hypot(*e))); p = np.array([x, y], float) - a; u, d = float(p @ e), abs(float(p @ np.array([e[1], -e[0]])))
        for c in w.get("chimeneas") or []:
            m = c.get("mueble") or {}; h0, h1 = float(m.get("h0", c["u0"])), float(m.get("h1", c["u1"])); fo = float((c.get("losa") or {}).get("fondo", 0.35))
            if d > fo + 0.12: continue
            if q["tipo"] in ("marco", "monitor", "tableta", "bandeja") and q["al"] > 0.35 and h0 - 0.12 < u < h1 + 0.12: return True
            if q["tipo"] == "caja" and q["an"] > 0.26 and abs(u - (h0 + h1) / 2) < 0.32 * (h1 - h0): return True
    return False


def dibujar_ladrillo(color, junta=(176, 168, 156), px=900, filas=8, semilla=0):
    """un trozo de pared de ladrillo a soga que casa por los cuatro lados → (imagen, ancho, alto en metros)"""
    r = np.random.default_rng(semilla); L, A, J = 0.215, 0.065, 0.010; n = 3; W, H = int(n * (L + J) * px), int(filas * (A + J) * px); T = np.zeros((H, W, 3), np.float32) + np.asarray(junta, float) * 0.92; T *= (1 + ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 1.2, mode="wrap") * 0.10)[..., None]
    Z = np.zeros((H, W), np.float32); lo = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 9, mode="wrap"); lo /= lo.std(); fi = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 1.6, mode="wrap"); fi /= fi.std()
    for i in range(filas):
        y0, y1 = int((i * (A + J) + J / 2) * px), int((i * (A + J) + J / 2 + A) * px)
        for j in range(n):
            x0 = int(((j + 0.5 * (i % 2)) * (L + J) + J / 2) * px); I = np.arange(x0, x0 + int(L * px)); X = I % W; h, w = y1 - y0, len(I); u, v = np.minimum(np.arange(w), np.arange(w)[::-1]), np.minimum(np.arange(h), np.arange(h)[::-1]); d = np.minimum(u[None], v[:, None]) + 2.2 * fi[y0:y1][:, X]; m = np.clip((d - 1.5) / 2.5, 0, 1)[..., None]; Z[y0:y1, X] = np.maximum(Z[y0:y1, X], np.clip(d / (0.006 * px), 0, 1) ** 0.5 * (1 + 0.05 * lo[y0:y1][:, X]))
            c = np.asarray(color, float) * np.exp(r.normal(0, 0.16) + np.array([r.normal(0, .03), 0, r.normal(0, .05)])); T[y0:y1, X] = T[y0:y1, X] * (1 - m) + m * c * np.exp(0.07 * lo[y0:y1][:, X] + 0.06 * fi[y0:y1][:, X])[..., None]
    dibujar_ladrillo.relieve = np.clip(235 * ndimage.gaussian_filter(Z, 1.0, mode="wrap"), 0, 255).astype(np.uint8)      # (1 ene) cuánto sale cada punto: aquí se sabe, no hay que adivinarlo
    return np.clip(T, 0, 255).astype(np.uint8), W / px, H / px
