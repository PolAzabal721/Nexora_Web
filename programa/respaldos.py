"""(30 dic) El color de unas sillas forradas metidas debajo de una mesa. Su recorte es más mesa y más suelo que silla: ocho de piel negra salían beige (47204522). Aquí se busca el respaldo dentro de cada foto, se coge solo su centro y votan todas las sillas iguales."""
import numpy as np
from colores_vistos import lab, DE_MADERA


def muestras(f, detectar):
    """los respaldos de una foto → [(voto, color del centro)]"""
    from PIL import Image
    a = np.asarray(f.convert("RGB")); h, w = a.shape[:2]; S = []
    for et, s, u0, u1, v0, v1 in detectar(Image.fromarray(a), ("chair back. chair backrest.", "chair.")):
        an, al = (u1 - u0) * w, (v1 - v0) * h
        if s < 0.33 or an < 24 or al < 24 or an * al > 0.80 * w * h: continue
        q = (u0, u1, v0, v1)
        if any(max(0, min(q[1], r[1]) - max(q[0], r[0])) * max(0, min(q[3], r[3]) - max(q[2], r[2])) > 0.5 * min((q[1] - q[0]) * (q[3] - q[2]), (r[1] - r[0]) * (r[3] - r[2])) for _, _, r in S): continue
        arr, aba = (0.12, 0.42) if al > 1.25 * an else (0.25, 0.65)           # si sale entera, el respaldo es lo de arriba
        z = a[int((1 - v1) * h + arr * al):int((1 - v1) * h + aba * al) + 1, int((u0 + 0.32 * (u1 - u0)) * w):int((u0 + 0.68 * (u1 - u0)) * w) + 1].reshape(-1, 3).astype(float)
        if len(z) < 60: continue
        m = np.median(z, 0); L = lab(z.astype(np.float32)); d = np.linalg.norm((L - lab(m)) * [0.5, 1, 1], axis=1)
        if np.percentile(d, 70) > 13: continue                               # con barrotes o a medio tapar: no es la tela
        S.append((float(s), m, q))
    return [(s, m) for s, m, _ in S]


def votar(V, cerca=13.0):
    """V: [(voto, color)] → (color, qué parte de los votos se lleva, cuántas) del grupo más votado; la claridad cuenta la mitad: cambia con la luz"""
    if not V: return None
    s = np.array([v[0] for v in V]); C = np.array([v[1] for v in V], float); L = lab(C.astype(np.float32)).reshape(-1, 3) * [0.5, 1, 1]; D = np.linalg.norm(L[:, None] - L[None], axis=2) < cerca; k = int((D * s).sum(1).argmax()); g = D[k]
    return np.median(C[g], 0), float(s[g].sum() / s.sum()), int(g.sum())


def del_marco(c, C):
    """(31 dic) c: el color más votado en los respaldos; C: el que ya tenía cada silla. En una silla de madera tallada con el tapizado pequeño, casi todo el respaldo es marco: seis verdes salían marrones con 15 votos de 17 (48018872).
    Si lo votado es color de madera y la mitad de las sillas o más ya tenían otro, que no lo es y en el que están de acuerdo → ese color; si no, None"""
    ma = lambda q: q[0] >= q[1] >= q[2] and q[0] - q[2] > 0.30 * max(1.0, q[0])
    if not ma(c): return None
    N = [(1.0, np.asarray(q, float)) for q in C if not ma(q) and max(q) < 205]
    if len(N) < 2 or 2 * len(N) < len(C): return None
    r = votar(N); return r[0] if r[2] >= 2 and 2 * r[2] >= len(C) else None


def poner(t, objs, cams, X, detectar, fotos=None):
    """las sillas forradas que se repiten, con el color de su respaldo → cuántas cambian. Las de concha, no: son de madera o de plástico y ya se nombran bien"""
    G = {}; n = 0
    for o in objs:
        if o["tipo"] == "silla" and o.get("estilo") not in DE_MADERA + ("oficina", "concha", "barra", "reposapies", "puf"): G.setdefault(o.get("estilo"), []).append(o)
    for es, S in G.items():
        if len(S) < 3: continue
        if fotos: F = [f for o in S for f in fotos(o)]
        else:
            import verificador
            F = [f[0] for o in S for f in verificador.recortes(cams, o, X, n=4)]
        V = [m for f in F[:24] for m in muestras(f, detectar)]; r = votar(V)
        if r is None or r[2] < 5 or r[1] < 0.55: t.log(f"respaldos de {len(S)} sillas ({es}): sin color claro ({len(V)} vistos" + (f", el más votado {[int(v) for v in r[0]]} con {r[1]:.2f}" if r else "") + ")"); continue
        t.log(f"respaldos de {len(S)} sillas ({es}): {[int(v) for v in r[0]]} en {r[2]} de {len(V)} ({r[1]:.2f}); antes {[[int(v) for v in o['color']] for o in S]}")
        q_ = del_marco(r[0], [o["color"] for o in S])
        if q_ is not None:
            t.log(f"  pero eso es la madera del marco: la tela es {[int(v) for v in q_]}, como ya la tenían las sillas en que se ve")
            for o in S: o["color"] = [int(v) for v in q_]; o["_tapiceria"] = True; n += 1
            continue
        for o in S:
            g_ = o.get("_gan"); c = np.clip(r[0] * (np.ones(3) if g_ is None else np.array(g_, float)), 0, 250); p, q = lab(np.array(o["color"], np.float32)), lab(c.astype(np.float32))
            if np.linalg.norm((p - q) * [0.5, 1, 1]) > 7: o["color"] = [int(v) for v in c]; n += 1
    return n
