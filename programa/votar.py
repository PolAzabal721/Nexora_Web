# (24 dic) CAJAS POR VOTACIÓN, para el revisor. El revisor junta los recuadros que son el mismo mueble por el punto de la nube que se ve en su centro; si delante hay otra cosa (la silla detrás de la pantalla, la
# mesa llena de trastos, la tele negra que no tiene puntos) ese punto es el de delante y el mueble se quedaba sin caja: 141 de 1785 muebles en 174 casas. Aquí no se mira la nube: se prueba un mueble de medidas
# normales en cada punto de la planta y se cuenta en cuántas fotos cae justo encima de un recuadro del detector. Se coge el que más votos tiene, se afina, se apartan sus recuadros y se vuelve a empezar.
import math
import numpy as np
import revisor as rv

#       medidas que se prueban: largo, ancho, de dónde a dónde de alto
TAM = {"chair": [(.52, .50, 0, .85), (.75, .70, 0, .95)], "table": [(.50, .50, 0, .50), (1.05, .60, 0, .45), (1.2, .75, 0, .74), (1.8, .9, 0, .75)], "sofa": [(.90, .85, 0, .80), (1.6, .90, 0, .80), (2.3, .95, 0, .80)],
       "cabinet": [(.55, .45, 0, .85), (1.1, .48, 0, .85), (2.0, .60, 0, .90), (.9, .55, 0, 2.0), (1.9, .6, 0, 2.2), (.8, .35, 1.4, 2.1), (1.8, .35, 1.4, 2.15)], "bed": [(2.0, 1.0, 0, .6), (2.0, 1.55, 0, .75)],
       "electro": [(.6, .6, 0, .86), (.62, .65, 0, 1.8)], "tv": [(la, .09, z, z + al) for la, al in ((.55, .33), (.90, .53), (1.25, .72)) for z in (.5, .8, 1.1)]}


def rejilla(B, tam, paso=0.15, margen=0.25):
    """la misma caja puesta por toda la planta, a lo largo y a lo ancho → (N,7)"""
    la, an, z0, z1 = tam; gx, gy = (q.ravel() for q in np.meshgrid(np.arange(B["x0"] - margen, B["x1"] + margen + 1e-6, paso), np.arange(B["y0"] - margen, B["y1"] + margen + 1e-6, paso))); u = np.ones(len(gx))
    return np.concatenate([np.c_[gx, gy, u * sx, u * sy, 0 * u, u * z0, u * z1] for sx, sy in ([(la, an), (an, la)] if la - an > 0.08 else [(la, an)])])


def recuadros_todos(V, H):
    """muchas cajas rectas en todas las fotos: recuadro recortado (F,N,4), qué parte cae dentro y si está delante"""
    X = np.stack([np.stack([H[:, 0] + a * H[:, 2], H[:, 1] + b * H[:, 3], H[:, 5] if i % 2 == 0 else H[:, 6]], -1) for i, (a, b) in enumerate(zip(rv._SX, rv._SY))], 1).astype(np.float32); n = len(H); P = X.reshape(-1, 3); nf = len(V.C)
    R, fr, ok = np.zeros((nf, n, 4), np.float32), np.zeros((nf, n), np.float32), np.zeros((nf, n), bool)
    for f in range(nf):
        Y = P @ V.R[f].T.astype(np.float32) + V.t[f].astype(np.float32); z = Y[:, 2]; zz = np.where(z < 1e-3, 1e-3, z); x, y = Y[:, 0] / zz, Y[:, 1] / zz; r2 = np.minimum(x * x + y * y, 3.0); k1, k2, p1, p2 = V.k[f].astype(np.float32); ra = 1 + k1 * r2 + k2 * r2 * r2
        u = (V.f[f, 0] * (x * ra + 2 * p1 * x * y + p2 * (r2 + 2 * x * x)) + V.c[f, 0]).reshape(n, 8); v = (V.f[f, 1] * (y * ra + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y) + V.c[f, 1]).reshape(n, 8); a, b, c, d = u.min(1), v.min(1), u.max(1), v.max(1); W, A = V.wh[f]
        q = np.stack([np.clip(a, 0, W), np.clip(b, 0, A), np.clip(c, 0, W), np.clip(d, 0, A)], -1); R[f] = q; fr[f] = np.maximum(0, q[:, 2] - q[:, 0]) * np.maximum(0, q[:, 3] - q[:, 1]) / np.maximum(1e-6, (c - a) * (d - b)); ok[f] = (z.reshape(n, 8) * V.esc[f] > 0.1).all(1)
    return R, fr, ok


def unicos(dets, gr, smin=0.2):
    """los recuadros del grupo (y los de cosas parecidas, que valen menos), uno por mueble en cada foto"""
    K = sorted((d for d in dets if rv.vale(gr, d[1]) > 0 and d[2] * rv.vale(gr, d[1]) >= smin), key=lambda d: -d[2] * rv.vale(gr, d[1])); por = {}; U = []
    for d in K:
        if not any(rv.iou(q[None], d[3][None])[0] > 0.6 for q in por.setdefault(d[0], [])): por[d[0]].append(d[3]); U.append(d)
    return U


def votar(V, dets, B, gr, minimo=1.0, tope=30):
    """→ [dict(b, iou, n, s, ns)], de más votada a menos"""
    K = unicos(dets, gr); E = []
    if len(K) < 2: return E
    FF = np.array([d[0] for d in K]); QQ = np.array([d[3] for d in K], np.float32).reshape(-1, 4); SS = np.array([d[2] * rv.vale(gr, d[1]) for d in K], np.float32); H = np.concatenate([rejilla(B, t) for t in TAM[gr]]); R, fr, ok = recuadros_todos(V, H); M = np.zeros((len(K), len(H)), np.float32)
    for k, f in enumerate(FF): M[k] = np.where(ok[f] & (fr[f] > 0.3), SS[k] * np.clip((rv.iou(R[f], QQ[k][None]) - 0.35) / 0.4, 0, 1), 0)
    libre = np.ones(len(K), np.float32)
    for _ in range(tope):
        T = libre @ M; a = int(T.argmax())
        if T[a] < minimo: break
        k = np.where(M[:, a] * libre > 0)[0]; k = k[np.argsort(-M[k, a] * libre[k])][:40]; b = tuple(float(q) for q in H[a]); x = np.where(ok[FF, a], rv.iou(R[FF, a], QQ), 0); g = rv.ajustar(V, FF[k], QQ[k].astype(float), SS[k].astype(float), b[:2], gr, ini=b)
        if g:                                                                 # la caja afinada, si explica lo mismo (o casi) que la de partida
            r, _, o_ = rv.recuadros(V, g[0]); y = np.where(o_[FF], rv.iou(r[FF], QQ), 0)
            if (SS[k] * np.clip((y[k] - 0.35) / 0.4, 0, 1)).sum() >= 0.6 * M[k, a].sum(): b, x = g[0], y
        n = len(set(FF[(x > 0.45) & (libre > 0.5)].tolist())); ex = np.clip((x - 0.35) / 0.25, 0, 1); libre = np.minimum(libre, 1 - ex); libre[k[:1]] = 0
        if n >= 2: E.append(dict(b=b, iou=float(np.average(x[k], weights=SS[k])), n=n, s=float(SS[k].mean()), ns=float((SS * ex).sum())))
    return E


def repetida(a, b, plano=0.7, alto=0.7):
    """¿la misma caja (en planta y de alto)?"""
    i = min(a[6], b[6]) - max(a[5], b[5]); return i > alto * (max(a[6], b[6]) - min(a[5], b[5])) and rv.pisar(a, b)[0] > plano
