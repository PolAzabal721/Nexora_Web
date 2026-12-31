"""(25 dic) Paredes de azulejo que no son todas iguales: columnas verdes y blancas, una cenefa de mariposas, piezas sueltas con dibujo. Se dibujaban con una sola pieza lisa del color de en medio, que no es el de ninguna.
Aquí se buscan las juntas de pie y las tumbadas (todas las paredes a la vez: la habitación lleva el mismo azulejo), se corta la pared pieza a pieza y se juntan las que son iguales. Una toalla, un grifo o una mampara no cuentan: no llevan la junta
alrededor. Con eso se sabe qué pieza va en cada sitio, se completa lo que tapan los muebles siguiendo el orden de las que se ven, y se monta la pared con las mejores fotos de cada clase de pieza."""
import math, os
import numpy as np
from scipy import ndimage
from comun import CFG

ANCHO, ALTO = (0.07, 0.62), (0.07, 0.62)                                      # de qué medida puede ser una pieza
CENEFA = (0.028, 0.14)
G = 0.002                                                                     # los perfiles, de dos en dos milímetros


def rayas(im, M, px, eje, d=0.009):
    """las rayas finas, de pie (eje 1) o tumbadas (eje 0): lo que cada punto se aparta de lo que tiene a los dos lados. En el canto de una toalla o de una sombra solo cambia un lado, y ahí no sale nada → (oscuras, claras, dónde vale), en logaritmo"""
    import cv2
    l = np.where(M, np.log(np.maximum(im.astype(np.float32).mean(2), 6)), 0).astype(np.float32); m = M.astype(np.float32); a, b = max(0.3, 0.0015 * px), max(0.3, 0.004 * px); z = lambda q: cv2.GaussianBlur(q, (0, 0), sigmaX=a if eje else b, sigmaY=b if eje else a); l = z(l) / np.maximum(z(m), 1e-3)
    k = max(2, int(round(d * px))); q = 2 * k + 3; ok = cv2.erode(M.astype(np.uint8), np.ones((1, q) if eje else (q, 1), np.uint8)) > 0; u, v = np.roll(l, k, 1 if eje else 0), np.roll(l, -k, 1 if eje else 0); return np.where(ok, np.maximum(0, np.minimum(u, v) - l), 0), np.where(ok, np.maximum(0, l - np.maximum(u, v)), 0), ok


def perfil(d, ok, px, eje, tira, desde=0.0, tope=0.10, hueco=0.02):
    """cómo son las juntas a lo largo de la pared, mirado por tiras de una pieza de ancho y quedándose con lo que dicen la mayoría: el canto de una toalla sale en una tira, una junta sale en todas → (perfil cada 2 mm, visto). A lo alto, de abajo arriba"""
    D, O = (d, ok) if eje else (d[::-1].T, ok[::-1].T); n = D.shape[0]; S = []
    for x in np.arange(desde - tira, n / px, tira):
        a, b = int(max(0, (x + hueco) * px)), int(min(n, (x + tira - hueco) * px))
        if b - a < 0.45 * tira * px: continue
        k = O[a:b].sum(0); s = np.where(k > 0.6 * (b - a), D[a:b].sum(0) / np.maximum(k, 1), np.nan)
        if np.isfinite(s).sum() > 0.2 * px: S.append(np.minimum(s, tope))
    N = int(D.shape[1] / px / G)
    if not S: return np.zeros(N), np.zeros(N, bool)
    S = np.array(S); v = np.isfinite(S).sum(0); s = np.zeros(S.shape[1]); q = v > 0; s[q] = np.nanmedian(S[:, q], 0); i = np.minimum(((np.arange(N) + 0.5) * G * px).astype(int), len(s) - 1); s = ndimage.gaussian_filter1d(s, 0.0015 * px)
    return s[i], v[i] >= max(1, 0.2 * v.max())


def _norma(s, v, manga=0.007, orilla=0.03):
    """listo para sumar: sin el fondo; cada junta un poco más ancha, que las fotos se pegan con un centímetro de error; y ninguna raya mucho más fuerte que las demás (el canto de la bañera no es una junta). Las orillas (suelo, techo, rincones) no cuentan: ahí siempre hay una raya"""
    v = v.copy(); o = int(orilla / G); v[:o] = v[len(v) - o:] = False
    if v.sum() * G < 0.3: return None
    q = np.where(v, np.maximum(0, s - np.median(s[v])), 0.0); pi = q[1:-1][(q[1:-1] >= q[:-2]) & (q[1:-1] > q[2:]) & (q[1:-1] > max(0.003, 0.12 * q.max()))]
    if len(pi) >= 3: q = np.minimum(q, 1.3 * float(np.median(pi)))
    k = int(2.2 * manga / G); T = np.stack([np.roll(q, d) * math.exp(-0.5 * (d * G / manga) ** 2) for d in range(-k, k + 1)]).max(0); q = np.where(v, T - np.median(T[v]), 0.0); return q, v, float(np.sqrt((q[v] ** 2).mean())) + 2e-3


def _sumas(q, v, k):
    """la suma de q en z, z+k, z+2k… y cuántas; y lo mismo a la mitad (donde no debería haber nada)"""
    n = len(q); A, C = np.where(v, q, 0.0), v.astype(float)
    for i in range(n - 1 - k, -1, -1): A[i] += A[i + k]; C[i] += C[i + k]
    return A, C


def _nota(A, C, B, D, sd):
    """cuánto se apartan las juntas de lo de en medio, en desviaciones"""
    j = np.where(C > 0, A / np.maximum(C, 1), 0); m = np.where(D > 0, B / np.maximum(D, 1), 0); return np.where(C >= 2, (j - np.maximum(0, m)) / sd * np.sqrt(np.maximum(C, 1)), 0)


def columnas(PF, rango=ANCHO):
    """PF: {pared: (perfil, visto)} → dict(an, nota, f={pared: dónde cae la primera junta}, n={pared: nota})"""
    P = {n: _norma(*p) for n, p in PF.items()}; me = None
    for k in range(int(rango[0] / G), int(rango[1] / G) + 1):
        F, Nn, tot = {}, {}, 0.0; h = k // 2
        for n, p in P.items():
            if p is None or len(p[0]) < k + 5: continue
            q, v, sd = p; A, C = _sumas(q, v, k); A, C = np.r_[A, np.zeros(k + h)], np.r_[C, np.zeros(k + h)]; z = _nota(A[:k], C[:k], np.where(np.arange(k) >= h, A[np.maximum(0, np.arange(k) - h)], A[h:h + k]), np.where(np.arange(k) >= h, C[np.maximum(0, np.arange(k) - h)], C[h:h + k]), sd); j = int(np.argmax(z)); F[n], Nn[n] = (j + 0.5) * G, float(z[j]); tot += max(0.0, float(z[j])) ** 2
        if F and (me is None or math.sqrt(tot) > me["nota"]): me = dict(an=k * G, nota=math.sqrt(tot), f=F, n=Nn)
    return me


def por_filas(d, ok, px, B, dz, tope=0.10, hueco=0.015):
    """el perfil a lo ancho de las filas pares y el de las impares, por separado → [(perfil, visto) pares, (perfil, visto) impares]"""
    H, W = d.shape; N = int(W / px / G); i = np.minimum(((np.arange(N) + 0.5) * G * px).astype(int), W - 1); S = ([], [])
    for r, (z0, z1, ce) in enumerate(B):
        a, b = int(max(0, H - (z1 + dz - hueco) * px)), int(min(H, H - (z0 + dz + hueco) * px))
        if ce or b - a < 0.5 * (z1 - z0) * px: continue
        k = ok[a:b].sum(0); s = np.where(k > 0.6 * (b - a), d[a:b].sum(0) / np.maximum(k, 1), np.nan)
        if np.isfinite(s).sum() > 0.2 * px: S[r % 2].append(np.clip(s, 0, tope))
    R = []
    for L in S:
        if not L: R.append((np.zeros(N), np.zeros(N, bool))); continue
        L = np.array(L); v = np.isfinite(L).any(0); s = np.zeros(W); s[v] = np.nanmedian(L[:, v], 0); R.append((ndimage.gaussian_filter1d(s, 0.0015 * px)[i], v[i]))
    return R


def corridas(PF, rango=ANCHO):
    """como columnas, pero a rompejuntas: las filas impares, corridas media pieza. PF: {pared: [pares, impares]}"""
    P = {n: [_norma(*q) for q in p] for n, p in PF.items()}; me = None
    for k in range(int(rango[0] / G), int(rango[1] / G) + 1):
        F, Nn, tot = {}, {}, 0.0; h = k // 2
        for n, p in P.items():
            A = np.zeros((2, k)); C = np.zeros((2, k)); sd = []
            for i, q in enumerate(p):
                if q is None or len(q[0]) < k + 5: continue
                a, c = _sumas(q[0], q[1], k); A[i], C[i] = a[:k], c[:k]; sd.append(q[2])
            if len(sd) < 2: continue                                          # hacen falta filas de las dos
            j_ = np.arange(k); o = (j_ + h) % k; z = _nota(A[0] + A[1][o], C[0] + C[1][o], A[0][o] + A[1], C[0][o] + C[1], float(np.mean(sd))); j = int(np.argmax(z)); F[n], Nn[n] = (j + 0.5) * G, float(z[j]); tot += max(0.0, float(z[j])) ** 2
        if F and (me is None or math.sqrt(tot) > me["nota"]): me = dict(an=k * G, nota=math.sqrt(tot), f=F, n=Nn)
    return me


def movida(im, M, px, an, f):
    """cuánto cambia la pared a lo ancho dentro de cada pieza, altura por altura: casi nada en un azulejo liso y mucho en una cenefa → (perfil cada 2 mm de abajo arriba, visto, cuántas tiras)"""
    import cv2
    l = np.log(np.maximum(im.astype(np.float32).mean(2), 6)); S = []
    for x in np.arange(f - an, M.shape[1] / px, an):
        a, b = int(max(0, (x + 0.015) * px)), int(min(M.shape[1], (x + an - 0.015) * px))
        if b - a < 0.45 * an * px: continue
        m = M[:, a:b]; n = m.sum(1); q = np.where(m, l[:, a:b], 0); hp = np.where(m, q - (q.sum(1) / np.maximum(n, 1))[:, None], 0).astype(np.float32); hp = np.where(m, hp - cv2.GaussianBlur(hp, (0, 0), sigmaX=0.03 * px, sigmaY=0.3), 0); s = np.where(n > 0.6 * (b - a), np.sqrt((hp ** 2).sum(1) / np.maximum(n, 1)), np.nan)
        if np.isfinite(s).sum() > 0.2 * px: S.append(s[::-1])
    N = int(M.shape[0] / px / G)
    if not S: return np.zeros(N), np.zeros(N, bool), np.zeros(N)
    S = np.array(S); v = np.isfinite(S).sum(0); s = np.zeros(S.shape[1]); q = v > 0; s[q] = np.nanmedian(S[:, q], 0); i = np.minimum(((np.arange(N) + 0.5) * G * px).astype(int), len(s) - 1); return ndimage.gaussian_filter1d(s, 0.002 * px)[i], q[i], v[i]


def cenefa(MV, H):
    """MV: {pared: movida} → {pared: (dónde empieza, dónde acaba)}: una franja estrecha con dibujo, a la misma altura en más de una pared (o en muchas piezas de una)"""
    C = []
    for n, (s, v, k) in MV.items():
        if v.sum() * G < 0.3: continue
        u = max(0.045, 3.0 * float(np.median(s[v]))); L, nl = ndimage.label((s > u) & v)
        for a, b in ((q[0].start, q[0].stop) for q in ndimage.find_objects(L)):
            p = float(s[a:b].max()); h = u if p < 2 * u else 0.4 * p; i = np.where(s[a:b] > h)[0]; z0, z1 = (a + i[0]) * G, (a + i[-1] + 1) * G; al = [float(np.median(s[max(0, c):d][v[max(0, c):d]])) if v[max(0, c):d].any() else 9.0 for c, d in ((a - 25, a - 4), (b + 4, b + 25))]
            if CENEFA[0] - 0.008 <= z1 - z0 <= CENEFA[1] + 0.02 and 0.35 < z0 < H - 0.2 and min(al) < 0.35 * p: C.append((n, z0, z1, min(p, 0.3) * math.sqrt(float(np.median(k[a:b])))))
    me = None
    for n, z0, z1, _ in C:
        S = {}
        for m, a, b, q in C:
            if abs((a + b) - (z0 + z1)) < 0.12 and abs((b - a) - (z1 - z0)) < 0.045 and (m not in S or q > S[m][2]): S[m] = (a, b, q)
        t = sum(q for _, _, q in S.values()) * (1.0 if len(S) > 1 else 0.6)
        if me is None or t > me[0]: me = (t, S)
    return {n: q[:2] for n, q in me[1].items()} if me and me[0] > 0.35 else {}


def _pega(p, z, sg):
    """la junta de verdad que hay en el borde z de la cenefa, por fuera del dibujo (sg: −1 la de abajo, 1 la de arriba)"""
    s, v = p; q = np.where(v, s, 0); a, b = sorted((z - sg * 0.007, z + sg * 0.022)); i = np.arange(max(1, int(a / G)), min(len(q) - 1, int(b / G) + 1)); i = [k for k in i if q[k] >= q[k - 1] and q[k] >= q[k + 1] and q[k] > 0.008]
    if not i: return z
    m = max(q[k] for k in i); k = max((k for k in i if q[k] > 0.45 * m), key=lambda k: sg * k); return float((k + 0.5) * G)


def filas(PF, H, cen=None, baile=0.03, rango=ALTO):
    """las juntas tumbadas → dict(al, z (una junta; con cenefa, donde empieza), hc (alto de la cenefa o 0), nota, dz={pared: cuánto se aparta}, n). La cenefa parte la pared: las filas de debajo acaban en ella y las de encima empiezan en ella"""
    P = {n: _norma(*p) for n, p in PF.items()}; P = {n: p for n, p in P.items() if p}; N = int(H / G) + 1; me = None; b = int(baile / G)
    if not P: return None
    P = {n: (np.pad(q, (0, max(0, N - len(q))))[:N], np.pad(v, (0, max(0, N - len(v))))[:N], sd) for n, (q, v, sd) in P.items()}; hc = 0
    if cen: cen = {n: (_pega(PF[n], a, -1), _pega(PF[n], c, 1)) for n, (a, c) in cen.items() if n in P}; hc = int(round(float(np.median([c - a for a, c in cen.values()])) / G)); zm = float(np.mean([a for a, _ in cen.values()])); ce = {n: int(cen[n][0] / G) if n in cen else int(zm / G) for n in P}; an = {n: 5 if n in cen else 2 * b for n in P}      # donde empieza en cada pared, y cuánto puede bailar
    for k in range(int(max(rango[0], 1.5 * hc * G) / G), int(rango[1] / G) + 1):
        Z, T, tot = {}, {}, 0.0; h2 = k // 2; cero = np.zeros(2 * k + N)
        for n, (q, v, sd) in P.items():
            Au, Cu = _sumas(q, v, k); Ad, Cd = _sumas(q[::-1], v[::-1], k); Ad, Cd = Ad[::-1], Cd[::-1]; Au, Cu = np.r_[Au, cero], np.r_[Cu, cero]; z = np.arange(k) if not hc else np.arange(max(0, ce[n] - an[n]), min(N, ce[n] + an[n] + 1)); sube = lambda A, s: A[z + s]; baja = lambda A, s: np.where(z - s >= 0, A[np.maximum(z - s, 0)], 0.0)
            T[n] = _nota(baja(Ad, 0) + sube(Au, hc or k), baja(Cd, 0) + sube(Cu, hc or k), baja(Ad, h2) + sube(Au, hc + h2), baja(Cd, h2) + sube(Cu, hc + h2), sd); Z[n] = z
        if hc: tot = math.sqrt(sum(max(0.0, float(t.max())) ** 2 for t in T.values())); D = {n: (Z[n][int(np.argmax(t))] + 0.5) * G for n, t in T.items()}; zc = None
        else:                                                                 # sin cenefa: todas a la misma altura, con un poco de baile
            S = sum(np.maximum(0, ndimage.maximum_filter1d(t, min(2 * b + 1, k), mode="wrap")) ** 2 for t in T.values()); j = int(np.argmax(S)); tot = math.sqrt(float(S[j])); D = {}
            for n, t in T.items(): r = np.arange(j - min(b, (k - 1) // 2), j + min(b, (k - 1) // 2) + 1); D[n] = (r[int(np.argmax(t[r % k]))] + 0.5) * G
        if me is None or tot > me["nota"]: me = dict(al=k * G, hc=hc * G, nota=tot, D=D, n={n: float(t.max()) for n, t in T.items()})
    D = me.pop("D"); p = [max(0.01, me["n"][n]) ** 2 for n in D]; me["z"] = float(np.average(list(D.values()), weights=p)); me["dz"] = {n: float(d - me["z"]) for n, d in D.items()}; return me


def bandas(R, H):
    """las filas de abajo arriba: [(z0, z1, es la cenefa)]"""
    al, z, hc = R["al"], R["z"], R["hc"]; b = [(z - (k + 1) * al, z - k * al, False) for k in range(int(z / al) + 1) if z - k * al > 0.004][::-1]; c = z + hc; return b + ([(z, c, True)] if hc else []) + [(c + k * al, c + (k + 1) * al, False) for k in range(int((H - c) / al) + 1) if c + k * al < H - 0.004]


def _juntas(C, F):
    """cuánto se ve la rejilla: en un azulejo hay juntas de pie y tumbadas en la misma pared; en la puerta de un armario o en una ventana, solo de unas → (nota de todas, la de la pared que mejor se ve)"""
    J = [math.sqrt(max(0.0, C["n"].get(n, 0)) * max(0.0, z)) for n, z in F["n"].items()]; return math.sqrt(sum(j * j for j in J)), max(J)


def rejilla(PA, px, H, log=None, minimo=(4.5, 3.5), claro=(4.3, 3.2)):
    """PA: {pared: (foto enderezada, dónde se ve la pared)} → dict(an, f, al, z, hc, dz, nx, nz, claras, sh (0 en filas rectas, 0,5 a rompejuntas), nota) o None"""
    me = None; RX = {n: rayas(im, M, px, 1) for n, (im, M) in PA.items()}; RZ = {n: rayas(im, M, px, 0) for n, (im, M) in PA.items()}
    def tumbadas(cl, si, an, f):
        PV = {n: perfil(RZ[n][cl], RZ[n][2], px, 0, an, f.get(n, 0.0)) for n in si}; ce = cenefa({n: movida(*PA[n], px, an, f.get(n, 0.0)) for n in si}, H); F = filas(PV, H)
        if ce: F2 = filas(PV, H, ce); F = F2 if F2 and (F is None or F2["nota"] > 0.8 * F["nota"]) else F
        return F
    for cl in (0, 1):                                                         # juntas más oscuras que la pieza, o más claras
        C = columnas({n: perfil(r[cl], r[2], px, 1, 0.25) for n, r in RX.items()})
        if C and C["nota"] >= minimo[0]:
            F = tumbadas(cl, [n for n in PA if C["n"].get(n, 0) > 2.2] or list(PA), C["an"], C["f"])      # las tumbadas, solo donde se ven las de pie: el rodapié y la moldura de una pared pintada también son rayas
            j = _juntas(C, F) if F and F["nota"] >= minimo[1] else (0, 0)
            if j[0] >= claro[0] and j[1] >= claro[1] and (me is None or j[0] > me[0]): me = (j[0], C, F, cl, 0.0, j[1])
        # a rompejuntas, al revés: primero las filas (las que se ven claras en alguna pared) y con cada una se mira si las juntas de pie van corridas media pieza
        PV = {n: perfil(r[cl], r[2], px, 0, 0.25) for n, r in RZ.items()}; AL = []
        for n in PV:
            F = filas({n: PV[n]}, H)
            if F and F["nota"] > 2.8 and not any(abs(F["al"] - a) < 0.005 for a in AL): AL.append(F["al"])
        for al in AL:
            F = filas(PV, H, rango=(al - 0.004, al + 0.004)); C = corridas({n: por_filas(r[cl], r[2], px, bandas(F, H), F["dz"].get(n, 0.0)) for n, r in RX.items()}) if F else None
            if not C or C["nota"] < minimo[0]: continue
            j = _juntas(C, F) if F["nota"] >= minimo[1] and 0.8 < C["an"] / al < 6.5 else (0, 0)
            if j[0] >= claro[0] and j[1] >= claro[1] and (me is None or j[0] > (1.08 if me[4] == 0 else 1.0) * me[0]): me = (j[0], C, F, cl, 0.5, j[1])
    if me is None: return None
    no, C, F, cl, sh, mejor = me
    if log: log(f"juntas del azulejo ({'claras' if cl else 'oscuras'}{', a rompejuntas' if sh else ''}): cada {100 * C['an']:.1f} cm a lo ancho (nota {C['nota']:.1f}) y {100 * F['al']:.1f} a lo alto ({F['nota']:.1f})" + (f", con una cenefa de {100 * F['hc']:.0f} cm a {F['z']:.2f} m" if F["hc"] else "") + f"; nota {no:.1f}: " + ", ".join(f"{n} {C['n'].get(n, 0):.1f}/{F['n'].get(n, 0):.1f}" for n in PA))
    return dict(an=C["an"], f=C["f"], nx=C["n"], al=F["al"], z=F["z"], hc=F["hc"], dz=F["dz"], nz=F["n"], claras=cl, sh=sh, nota=no, mejor=mejor)


# ── de las juntas a las piezas ──
def lineas(p, espera, paso, suelta=0.18, tope=0.045, minimo=0.010):
    """las juntas de una pared, una a una: desde la que mejor se ve hacia los dos lados, cada una cerca de donde tocaría según la anterior (las fotos se pegan con algún centímetro de error) → posiciones"""
    s, v = p; q = np.where(v, s - (np.median(s[v]) if v.any() else 0), 0); r = max(0.008, min(tope, suelta * paso)); Z = list(espera)

    def mira(z):
        a, b = max(0, int((z - r) / G)), min(len(q), int((z + r) / G) + 1)
        if b - a < 3: return None
        x = (np.arange(a, b) + 0.5) * G; w = q[a:b] * np.exp(-0.5 * ((x - z) / (0.75 * r)) ** 2); k = int(np.argmax(w))
        if q[a:b][k] < minimo: return None
        c, d = max(0, k - 3), k + 4; t = np.maximum(q[a:b][c:d], 0); return float((x[c:d] * t).sum() / max(1e-9, t.sum())), float(w[k])
    M = [mira(z) for z in Z]
    if not any(M): return Z, [False] * len(Z)
    i0 = max((i for i in range(len(Z)) if M[i]), key=lambda i: M[i][1]); O, B = list(Z), [False] * len(Z); O[i0], B[i0] = M[i0][0], True
    for sg in (1, -1):
        i = i0 + sg
        while 0 <= i < len(Z): z = O[i - sg] + (Z[i] - Z[i - sg]); m = mira(z); O[i], B[i] = (m[0], True) if m else (z, False); i += sg
    return O, B


def cortar(im, M, px, X, Z, w, h):
    """las piezas de una pared, cada una llevada a su medida: X, juntas de pie; Z, tumbadas (de abajo arriba); w, h: los puntos de ancho y los de alto de cada fila → {(fila, columna): (foto, dónde se ve)}"""
    import cv2
    H, W = M.shape; out = {}; I = np.where(M[..., None], im, 0).astype(np.float32); K = M.astype(np.float32)
    for r in range(len(Z) - 1):
        hr = h[r]
        for c in range(len(X) - 1):
            x0, x1, y0, y1 = X[c] * px, X[c + 1] * px, H - Z[r + 1] * px, H - Z[r] * px
            if min(x1, W) - max(x0, 0) < 0.3 * (x1 - x0) or min(y1, H) - max(y0, 0) < 0.3 * (y1 - y0): continue
            u = (x0 + (np.arange(w) + 0.5) / w * (x1 - x0) - 0.5).astype(np.float32); v = (y0 + (np.arange(hr) + 0.5) / hr * (y1 - y0) - 0.5).astype(np.float32); u, v = np.meshgrid(u, v); m = cv2.remap(K, u, v, cv2.INTER_LINEAR, borderValue=0)
            if (m > 0.98).mean() < 0.3: continue
            out[(r, c)] = (cv2.remap(I, u, v, cv2.INTER_LINEAR, borderValue=0) / np.maximum(m, 1e-3)[..., None], m > 0.98)
    return out


def con_junta(D, ok, px, X, Z, H, tipica):
    """cuántos de los lados de cada pieza llevan junta, de los que se ven → {(fila, columna): (con junta, vistos)}. D: (rayas de pie, rayas tumbadas)"""
    g_ = max(1, int(0.007 * px)); T = {}

    def lado(d, o, a, b, c, eje):
        a, b = int(a + 0.12 * (b - a)), int(b - 0.12 * (b - a)); c0, c1 = max(0, int(c) - g_), int(c) + g_ + 1; q, k = (d[a:b, c0:c1], o[a:b, c0:c1]) if eje else (d[c0:c1, a:b].T, o[c0:c1, a:b].T)
        if q.size == 0 or a < 0 or k.mean() < 0.6: return None
        return float(np.minimum(q.max(1), 2 * tipica).mean())
    for r in range(len(Z) - 1):
        y0, y1 = H * px - Z[r + 1] * px, H * px - Z[r] * px
        for c in range(len(X) - 1):
            x0, x1 = X[c] * px, X[c + 1] * px; L = [lado(D[0], ok[0], max(0, y0), y1, x, 1) for x in (x0, x1) if x > 0] + [lado(D[1], ok[1], max(0, x0), x1, y, 0) for y in (y0, y1) if y > 0]; L = [q for q in L if q is not None]; T[(r, c)] = (sum(q > 0.38 * tipica for q in L), len(L))
    return T


def piezas(PA, R, px, H):
    """las que se ven y llevan su junta alrededor → ([dict(n, r, c, im, ok, base (color, en logaritmo), quieta (cuánto de ella es de ese color), cen, x, z)], filas nominales, {pared: dónde empieza cada columna (en las filas pares)}, {pared: (con junta, vistas)})"""
    B = bandas(R, H); w = int(round(R["an"] * px)); hs = [max(4, int(round((b - a) * px))) for a, b, _ in B]; L, CO, CU = [], {}, {}; sh = R.get("sh", 0.0)
    for n, (im, M) in PA.items():
        rx, rz = rayas(im, M, px, 1), rayas(im, M, px, 0); cl = R["claras"]; largo = M.shape[1] / px; f = R["f"].get(n, 0.0) % R["an"]; dz = R["dz"].get(n, 0.0) if R["nz"].get(n, 0) > 1.5 else 0.0; Z = [B[0][0] + dz] + [b[1] + dz for b in B]; pz_ = perfil(rz[cl], rz[2], px, 0, R["an"], f); Z, bz = lineas(pz_, Z, R["al"]); si = vi = 0; XX = []
        for pa, p_ in enumerate(por_filas(rx[cl], rx[2], px, B, dz) if sh else [perfil(rx[cl], rx[2], px, 1, 0.25)]): XX.append((*lineas(p_, list(np.arange(f - R["an"], largo + R["an"], R["an"]) + pa * sh * R["an"]), R["an"], tope=0.03), p_))
        ti = [p[0][min(len(p[0]) - 1, max(0, int(q / G)))] for p, S, b in [(q[2], q[0], q[1]) for q in XX] + [(pz_, Z, bz)] for q, s_ in zip(S, b) if s_]; ti = max(0.012, float(np.median(ti)) if ti else 0.03); CO[n] = [float(x) for x in XX[0][0][:-1]]
        for pa, (X, _, _) in enumerate(XX):
            T = cortar(im, M, px, X, Z, w, hs); J = con_junta((rx[cl], rz[cl]), (rx[2], rz[2]), px, X, Z, M.shape[0] / px, ti)
            for (r, c), (q, ok) in T.items():
                if sh and r % 2 != pa: continue
                a, b = J[(r, c)]; h = q.shape[0]; x, z = (c + 0.5 + pa * sh) * R["an"], 0.5 * (B[r][0] + B[r][1])
                if ok.mean() < 0.55 or b < 2: continue
                vi += 1
                if a < max(2, b - 1): continue
                if B[r][2]: L.append(dict(n=n, r=r, c=c, im=q, ok=ok, cen=True, lados=a, x=x, z=z)); si += 1; continue
                i = np.zeros(ok.shape, bool); i[int(.1 * h):int(.9 * h) + 1, int(.1 * w):int(.9 * w) + 1] = True; i &= ok; l = np.log(np.maximum(q[i], 6)); ba = np.median(l, 0); d = np.abs(l - ba).max(1); L.append(dict(n=n, r=r, c=c, im=q, ok=ok, base=ba, quieta=float((d < 0.13).mean()), cen=False, x=x, z=z, lados=a)); si += 1
        CU[n] = (si, vi)
    return L, B, CO, CU


SL, ST, TOPE = 0.065, 0.028, 12.0                                             # lo que bailan la claridad y el tono de una pieza a otra igual, y a partir de cuándo da lo mismo que se parezca poco o nada


def _lejos(r):
    """distancia (en desviaciones, al cuadrado) de un color a otro: el tono manda más que la claridad"""
    l = r.mean(-1, keepdims=True); return (l[..., 0] / SL) ** 2 + ((r - l) ** 2).sum(-1) / ST ** 2


def _base(X): return np.c_[np.ones(len(X)), X, X[:, 0] ** 2, X[:, 1] ** 2]


PL, PT = np.array([0.45, 0.22, 0.22, 0.10, 0.16]), np.array([0.08, 0.03, 0.03, 0.01, 0.01])


def _luz(B, X, C, w, vueltas=8, cen=None, desde=0):
    """la luz de una pared (un color de más, una rampa y su curva) y de qué clase es cada pieza, sabiendo los colores C de las clases → (coste, luz 5×3, clases). Se prueba suponiendo que la clase que más hay es cada una de ellas. cen: el tono de la luz en las demás; desde: cuántas piezas más se prueban como punto de partida"""
    cen = np.zeros(3) if cen is None else cen; B = B - cen; A = _base(X); me = None; med = np.median(B, 0); reg = lambda S: float(((S.mean(1) / PL) ** 2).sum() + (((S - S.mean(1, keepdims=True)) / PT[:, None]) ** 2).sum())
    for s0 in [np.zeros(3)] + [med - c for c in C] + [B[i] - c for i in (np.linspace(0, len(B) - 1, min(desde, len(B))).astype(int) if desde else ()) for c in C]:
        S = np.zeros((5, 3)); S[0] = s0
        for _ in range(vueltas):
            d = _lejos((B - A @ S)[:, None] - C[None]); j = d.argmin(1); e = d[np.arange(len(B)), j]; p = w * np.where(e < TOPE, 1.0, 0.2 * TOPE / np.maximum(e, 1e-6)); y = B - C[j]; l = np.repeat(y.mean(1, keepdims=True), 3, 1); t = y - l; Ap = (A * p[:, None]).T
            S = np.linalg.solve(Ap @ A / SL ** 2 + np.diag(1 / PL ** 2), Ap @ l / SL ** 2) + np.linalg.solve(Ap @ A / ST ** 2 + np.diag(1 / PT ** 2), Ap @ t / ST ** 2)      # la claridad cambia mucho de un sitio a otro; el tono, poco
        d = _lejos((B - A @ S)[:, None] - C[None]); co = float((w * np.minimum(d.min(1), TOPE)).sum()) + reg(S)
        if me is None or co < me[0]: me = (co, S, d.argmin(1))
    me[1][0] += cen; return me


def _de_verdad(Q, J, C):
    """dos clases son distintas si se nota al pasar de una pieza a la de al lado; si solo se nota de una punta a otra de la pared, es la luz"""
    S = {}; E = {(p["n"], p["r"], p["c"]): i for i, p in enumerate(Q)}; ok = set()
    for (n, r, c), i in E.items():
        for v in ((n, r, c + 1), (n, r + 1, c), (n, r + 2, c) if (n, r + 1, c) not in E else None):
            j = E.get(v)
            if j is not None and J[i] != J[j]: a, b = sorted((int(J[i]), int(J[j]))); u = C[a] - C[b]; d = (Q[i]["base"] - Q[j]["base"]) * (1 if J[i] == a else -1); S.setdefault((a, b), []).append(float(d @ u / max(1e-6, u @ u)))
    for (a, b), v in S.items():
        if len(v) >= 3 and np.median(v) > 0.6: ok |= {a, b}
    return len(ok) == len(C)


def clases(L, kmax=4, log=None):
    """de cuántos colores son las piezas y de cuál es cada una, quitando a la vez la luz de cada pared: una pieza blanca en la sombra no es de otra clase que una blanca al lado de la ventana. Pone en cada una "k", "luz" y "lejos" → centros (color, en logaritmo)"""
    P = [p for p in L if not p["cen"]]; Q = [p for p in P if p["quieta"] > 0.8 and np.exp(p["base"]).max() < 238]      # lo quemado por una lámpara no tiene color que mirar
    if len(Q) < 6: return None
    N = sorted({p["n"] for p in Q}, key=lambda n: -sum(p["n"] == n for p in Q)); de = {n: [i for i, p in enumerate(Q) if p["n"] == n] for n in N}; BB = {n: np.array([Q[i]["base"] for i in de[n]]) for n in N}; XX = {n: np.array([[Q[i]["x"], Q[i]["z"]] for i in de[n]]) for n in N}; m0 = {n: XX[n].mean(0) for n in N}; w = {n: np.array([min(1.0, max(0.2, (Q[i]["quieta"] - 0.75) / 0.2)) for i in de[n]]) for n in N}; r = np.random.default_rng(0); me = None
    for K in range(1, kmax + 1):
        b = None
        for ini in range(1 if K == 1 else 12):
            n = N[ini % min(3, len(N))]; q = BB[n]
            if len(q) < 3 * K: continue
            C = np.median(q, 0)[None] if K == 1 else q[r.choice(len(q), K, replace=False)]
            cen = np.zeros(3)
            for _ in range(8):
                R = {m: _luz(BB[m], XX[m] - m0[m], C, w[m], cen=cen) for m in N}; se = [(np.sort(np.bincount(R[m][2], minlength=K))[-2], R[m][1][0] - R[m][1][0].mean()) for m in N if K > 1 and np.sort(np.bincount(R[m][2], minlength=K))[-2] >= 2]      # las paredes con piezas de dos colores: en esas no hay duda de cuál es cuál
                cen = np.average([q[1] for q in se], axis=0, weights=[q[0] for q in se]) if se else np.zeros(3); Z = np.concatenate([BB[m] - _base(XX[m] - m0[m]) @ R[m][1] for m in N]); J = np.concatenate([R[m][2] for m in N]); d = _lejos(Z - C[J]) < TOPE; C2 = np.stack([np.median(Z[(J == k) & d], 0) if ((J == k) & d).sum() >= 2 else C[k] for k in range(K)])
                if np.abs(C2 - C).max() < 1e-3: break
                C = C2
            c = sum(q_[0] for q_ in R.values()) + 16.0 * K
            if b is None or c < b[0]: b = (c, C, R)
        if b is None: continue
        for _ in range(4 if K > 1 else 0):                                    # y con la mejor, cada pared otra vez desde muchos sitios: si no, a veces la luz de una se come la diferencia entre dos colores
            C = b[1]; se = [(np.sort(np.bincount(b[2][m][2], minlength=K))[-2], b[2][m][1][0] - b[2][m][1][0].mean()) for m in N if np.sort(np.bincount(b[2][m][2], minlength=K))[-2] >= 2]; cen = np.average([q[1] for q in se], axis=0, weights=[q[0] for q in se]) if se else np.zeros(3); R = {m: _luz(BB[m], XX[m] - m0[m], C, w[m], cen=cen, desde=7) for m in N}
            Z = np.concatenate([BB[m] - _base(XX[m] - m0[m]) @ R[m][1] for m in N]); J = np.concatenate([R[m][2] for m in N]); d = _lejos(Z - C[J]) < TOPE; C2 = np.stack([np.median(Z[(J == k) & d], 0) if ((J == k) & d).sum() >= 2 else C[k] for k in range(K)]); c = sum(q_[0] for q_ in R.values()) + 16.0 * K; b = (c, C2, R)
        _, C, R = b; J = np.zeros(len(Q), int)
        for m in N: J[de[m]] = R[m][2]
        n_ = np.bincount(J, minlength=K); sep = min([9.0] + [math.sqrt(float(_lejos(C[i] - C[j]))) for i in range(K) for j in range(i)]); va = K == 1 or sep > 4 and n_.min() >= max(3, 0.05 * len(Q)) and _de_verdad(Q, J, C)
        if log: log(f"{K} colores: coste {b[0]:.0f}, separados {sep:.1f}, piezas {n_.tolist()}, {'valen' if va else 'no valen'}")
        if va and (me is None or b[0] < me[0]): me = b
    _, C, R = me; de_ = np.median(np.concatenate([_base(XX[m] - m0[m]) @ R[m][1] for m in N]), 0); C = C + de_; o = np.argsort(-C.mean(1)); C = C[o]      # de la más clara a la más oscura, con la luz media de la habitación
    for m in N: R[m][1][0] -= de_
    for p in L:
        n = p["n"]
        if p["cen"]: p["luz"] = (_base(np.array([[p["x"], p["z"]]]) - m0[n]) @ R[n][1])[0] if n in R else None; continue
        p["quemada"] = bool(np.exp(p["base"]).max() >= 238)
        if n not in R: p.update(k=int(_lejos(p["base"] - C).argmin()), luz=np.zeros(3), lejos=99.0); continue
        p["luz"] = (_base(np.array([[p["x"], p["z"]]]) - m0[n]) @ R[n][1])[0]; d2 = _lejos(p["base"] - p["luz"] - C); p["k"], p["lejos"], p["d2"] = int(d2.argmin()), math.sqrt(float(d2.min())), d2
    return C


def _voto(T, K, pi, a=0.5):
    """de los votos (filas) a la clase más probable, con un poco de costumbre"""
    n = np.bincount(T, minlength=K).astype(float) if len(T) else np.zeros(K); return (n + a * pi) / (n.sum() + a)


def _orden(CO, K, pi):
    """CO: {pared: [clase de cada columna o −1]} → si las columnas siguen un orden que se repite (verde, blanca, blanca…), ese orden y por dónde empieza en cada pared"""
    import itertools
    N = sum(sum(k >= 0 for k in v) for v in CO.values()); me = None
    if N < 5 or K < 2: return None
    for p in range(2, 6 if K == 2 else 5):
        for pa in itertools.product(range(K), repeat=p):
            if len(set(pa)) < 2 or any(p % q == 0 and pa == pa[:q] * (p // q) for q in range(1, p)): continue
            ac = 0; F = {}
            for n, v in CO.items():
                s = [sum(k == pa[(i + f) % p] for i, k in enumerate(v) if k >= 0) for f in range(p)]; f = int(np.argmax(s)); F[n] = f; ac += s[f]
            no = ac / N - 0.035 * p
            if me is None or no > me[0]: me = (no, ac / N, pa, F)
    return me[2:] if me and me[1] >= 0.88 and N >= 2 * len(me[2]) else None


def reparto(L, CO, nf, C, log=None):
    """qué pieza va en cada sitio de cada pared: lo que se ve, tal cual; lo que no, como manden las columnas o las filas (se prueba con las que se ven cuál de las dos cosas acierta más) → {pared: clases (filas × columnas), −2 en la cenefa}"""
    K = len(C); T = {n: np.full((nf, len(c)), -1) for n, c in CO.items()}; V = [p for p in L if not p["cen"] and p["quieta"] > 0.8 and p["lejos"] < 3.0 and not p["quemada"]]
    for p in V: T[p["n"]][p["r"], p["c"]] = p["k"]
    if K == 1 or not V: return {n: np.zeros_like(t) for n, t in T.items()}, 1.0, "todas iguales"
    ks = np.array([p["k"] for p in V]); pi = np.bincount(ks, minlength=K) / len(ks); fila = {r: np.array([p["k"] for p in V if p["r"] == r], int) for r in range(nf)}
    def col(n, c, sin=None, quita=()): t = [T[n][r, c] for r in range(nf) if r != sin and r not in quita and T[n][r, c] >= 0]; return np.array(t, int)
    esp = {}                                                                  # filas que se saltan el orden de las columnas (la de abajo, toda verde)
    for r, f in fila.items():
        if len(f) < 4: continue
        k = int(np.bincount(f, minlength=K).argmax()); de = [(p["k"], _voto(col(p["n"], p["c"], r), K, pi)) for p in V if p["r"] == r and len(col(p["n"], p["c"], r)) >= 2]
        po = {}
        for p in V:
            if p["r"] == r: po.setdefault(p["n"], []).append(p["k"])
        firme = sum(len(v) >= 2 for v in po.values()) >= 2 or max(map(len, po.values())) >= 5      # en dos paredes, o en cinco piezas seguidas de una: abajo del todo, a oscuras, cuatro se pueden mirar mal
        if firme and (f == k).mean() >= 0.85 and len(de) >= 4 and np.mean([v.argmax() == q for q, v in de]) < 0.7: esp[r] = k
    def por_columna(n, r, c): return _voto(col(n, c, r, esp), K, pi)
    def por_fila(n, r, c): f = list(fila[r]); k = T[n][r, c]; (k >= 0 and f.remove(k)); return _voto(np.array(f, int), K, pi)
    modos = {"por columnas": lambda n, r, c: por_columna(n, r, c), "por filas": por_fila, "columnas y filas": lambda n, r, c: por_columna(n, r, c) * por_fila(n, r, c) / np.maximum(pi, 0.02)}; ac = {m: float(np.mean([int(np.argmax(g_(p["n"], p["r"], p["c"]))) == p["k"] if p["r"] not in esp else 1.0 for p in V])) for m, g_ in modos.items()}; base = float(pi.max()); m = max(ac, key=lambda q: ac[q] + (0.06 if q == "por columnas" else 0.05 if q == "por filas" else 0.0)); azar = ac[m] < base + 0.35 * (1 - base)
    CC = {n: [(lambda t: int(np.argmax(_voto(t, K, pi))) if len(t) else -1)(col(n, c, None, esp)) for c in range(t.shape[1])] for n, t in T.items()}; o = _orden(CC, K, pi) if m == "por columnas" and not azar else None; rn = np.random.default_rng(7); out = {}
    if not azar:                                                              # una pieza que se ha mirado a oscuras y puede ser de las dos: lo que digan las demás de su columna (o de su fila)
        for p in V:
            r, c, n = p["r"], p["c"], p["n"]
            if r in esp or p.get("d2") is None: continue
            k = int(np.argmax(np.log(np.maximum(modos[m](n, r, c), 1e-3)) - 0.25 * (p["d2"] - p["d2"].min())))
            if k != T[n][r, c]: p["_k"] = k
        for p in V:
            if "_k" in p: T[p["n"]][p["r"], p["c"]] = p["k"] = p.pop("_k")
    for n, t in T.items():
        t = t.copy(); cc = [k if k >= 0 else (o[0][(i + o[1][n]) % len(o[0])] if o else int(rn.choice(K, p=pi))) for i, k in enumerate(CC[n])]
        for r in range(nf):
            for c in range(t.shape[1]):
                if t[r, c] >= 0: continue
                t[r, c] = esp[r] if r in esp else int(rn.choice(K, p=pi)) if azar else cc[c] if m == "por columnas" else int(np.argmax(modos[m](n, r, c)))
        out[n] = t
    if log: log("orden de las piezas: " + (f"sin orden ({base:.2f} a ojo)" if azar else f"{m} (acierta {100 * ac[m]:.0f} % de las {len(V)} que se ven)" + (f"; las columnas se repiten {''.join(map(str, o[0]))}" if o else "") + (f"; filas aparte: {esp}" if esp else "")))
    return out, ac[m], m if not azar else "sin orden"


def dibujos(L, C):
    """piezas sueltas con un dibujo en medio (una mariposa): una mancha recogida, que no toca los bordes, y que sale en más de una pieza (un gancho o una jabonera no se repite). Deja en cada una "mancha": dónde está el dibujo"""
    X = []
    for p in L:
        if p["cen"] or not 0.72 < p["quieta"] < 0.975 or p["lejos"] > 3.5 or p["quemada"] or p["ok"].mean() < 0.7: continue
        l = np.log(np.maximum(p["im"], 6)); d = (np.abs(l - p["base"]).max(2) > 0.16) & p["ok"]; h, w = d.shape; q, nq = ndimage.label(ndimage.binary_closing(d, iterations=max(1, w // 40)) & p["ok"])
        if not nq: continue
        de = np.zeros(d.shape, bool); fu = 0.0; a_, b_ = int(0.085 * h), int(0.085 * w); ve = ndimage.binary_erosion(p["ok"], iterations=2, border_value=1)
        for k, (sy, sx) in enumerate(ndimage.find_objects(q)):
            z = q[sy, sx] == k + 1
            if sy.start >= a_ and sy.stop <= h - a_ and sx.start >= b_ and sx.stop <= w - b_ and ve[sy, sx][z].all(): de[sy, sx] |= z
            else: fu += float(z[max(0, a_ - sy.start):max(0, h - a_ - sy.start), max(0, b_ - sx.start):max(0, w - b_ - sx.start)].sum())      # lo que entra desde la orilla: una barra, una toalla
        a = float(de.sum()) / de.size
        if 0.012 < a < 0.22 and fu < 0.5 * de.sum(): X.append((p, a, np.median(l[de] - p["base"], 0), de))
    R = [(p, de) for i, (p, a, t, de) in enumerate(X) if any(j != i and 0.35 < a / b < 2.9 and np.abs(t - u).max() < 0.5 for j, (_, b, u, _) in enumerate(X))]
    for p, de in R: p["mancha"] = de
    return [p for p, _ in R]


def _suelta(p, fondo):
    """el dibujo de una pieza sobre una limpia de su clase"""
    import cv2
    q = np.log(np.maximum(_limpia(p, orla=0), 4)); h, w = q.shape[:2]; f = np.log(np.maximum(cv2.resize(np.ascontiguousarray(fondo, np.float32), (w, h), interpolation=cv2.INTER_AREA), 4)); m = ndimage.binary_dilation(p["mancha"], iterations=max(2, w // 30)); a = np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(1.0, w / 60)) * 1.6 - 0.3, 0, 1)[..., None]; b = p["base"] - p["luz"]; return np.exp(f * (1 - a) + (q - b + np.median(f.reshape(-1, 3), 0)) * a)


def _limpia(p, cuanto=0.85, orla=0.09):
    """la pieza sin la luz de su sitio y sin la rampa de claridad que le quede"""
    l = np.log(np.maximum(p["im"], 4)) - p["luz"]; h, w = l.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]; A = np.c_[np.ones(h * w), xx.ravel() / w - 0.5, yy.ravel() / h - 0.5]; g_ = l.mean(2).ravel(); m = (np.abs(g_ - np.median(g_)) < 0.10) & p["ok"].ravel()
    if m.sum() > 50: S = np.linalg.lstsq(A[m], g_[m], rcond=None)[0]; l = l - cuanto * (A[:, 1:] @ S[1:]).reshape(h, w)[..., None]
    if orla: a, b = max(1, int(orla * h)), max(1, int(orla * w)); l = np.pad(l[a:h - a, b:w - b], ((a, a), (b, b), (0, 0)), mode="reflect")      # en la orilla se cuela la junta, o la pieza de al lado: ahí va lo de dentro, reflejado
    return np.exp(l)


def _nitida(p): d = np.log(np.maximum(p["im"].mean(2), 6)); h, w = d.shape; i = (slice(int(.12 * h), int(.88 * h) + 1), slice(int(.12 * w), int(.88 * w) + 1)); return float(np.abs(ndimage.laplace(d)[i]).mean()), i


def _plana(q, cuanto=0.8):
    """sin las manchas grandes de luz que le quedan a una pieza lisa"""
    import cv2
    l = np.log(np.maximum(q, 4)).astype(np.float32); h, w = l.shape[:2]; b = cv2.GaussianBlur(l, (0, 0), sigmaX=0.16 * w, sigmaY=0.16 * h, borderType=cv2.BORDER_REFLECT); return np.exp(l - cuanto * (b - b.mean((0, 1))))


def biblioteca(L, C, tope=6):
    """las mejores fotos de cada clase de pieza, ya sin luz → ([[foto…] de cada clase], [foto… de la cenefa])"""
    B = []
    for k in range(len(C)):
        F = []
        for li in ((0.97, 2.0, 0.97, 3), (0.93, 2.5, 0.9, 2)):
            for p in L:
                if p["cen"] or p["k"] != k or p["quieta"] < li[0] or p["lejos"] > li[1] or p["ok"].mean() < li[2] or p["quemada"] or p["lados"] < li[3]: continue
                q = _plana(_limpia(p)); l = np.log(np.maximum(q, 4)); b = np.median(l.reshape(-1, 3), 0); s = ndimage.gaussian_filter(np.abs(l - b).max(2), 1.0); F.append((float(np.percentile(s, 99.5)) + 0.25 * float(np.abs(p["luz"] - p["luz"].mean()).max()), np.exp(l + 0.85 * (C[k] - b))))      # la primera, la más limpia; y que no salga una más amarilla que otra
            if len(F) >= 3: break
        F.sort(key=lambda f: f[0]); B.append([q for s, q in F[:tope] if s < max(0.035, 1.5 * F[0][0])] if F else [])
    Z = [p for p in L if p["cen"] and p["luz"] is not None and p["ok"].mean() > 0.95]; N = []
    if Z:
        E = []
        for p in Z: l = np.log(np.maximum(p["im"].mean(2), 6)); l = l - np.median(l); E.append(np.clip(ndimage.gaussian_filter(l, 1.0), -0.6, 0.3))
        def pa(a, b): c = np.fft.irfft2(np.fft.rfft2(a - a.mean()) * np.conj(np.fft.rfft2(b - b.mean())), a.shape) / max(1e-6, a.std() * b.std() * a.size); w = max(1, a.shape[1] // 12); h = max(1, a.shape[0] // 6); return float(max(c[:h + 1, :w + 1].max(), c[-h:, :w + 1].max(), c[:h + 1, -w:].max(), c[-h:, -w:].max()))
        S = np.array([[pa(a, b) for b in E] for a in E]); np.fill_diagonal(S, np.nan); me = np.nanmedian(S, 1) if len(E) > 2 else np.ones(len(E)); i0 = int(np.nanargmax(me)); o = [i0] + [i for i in np.argsort(-me) if i != i0 and (len(E) < 3 or S[i0, i] > 0.5)]; sg = {i: float(np.abs(ndimage.laplace(np.log(np.maximum(Z[i]["im"].mean(2), 6)))).mean()) for i in o}; m = max(sg.values()); o = [i for i in o if sg[i] > 0.6 * m][:4] or o[:1]; N = [_limpia(Z[i], 0.0, 0) for i in o]
    return B, N


def color_de_la_loza(t, esc):
    """el inodoro, el lavabo y la bañera son blancos: su color en la nube dice de qué color es la luz del baño → color o None"""
    try: z = np.load(t.ruta("nube.npz")); X, C = z["xyz"], z["rgb"].astype(float)
    except Exception: return None
    V = []
    for o in esc["objetos"]:
        if o["tipo"] not in ("inodoro", "lavabo", "banera", "bide"): continue
        b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); d = X[:, :2] - [b["cx"], b["cy"]]; u, v = np.abs(d @ [c, s]), np.abs(d @ [-s, c]); m = (u < b["sx"] / 2 - 0.02) & (v < b["sy"] / 2 - 0.02) & (X[:, 2] > max(0.12, b["z0"] + 0.05)) & (X[:, 2] < b["z1"] - 0.01)
        if m.sum() > 150: q = C[m]; l = q.mean(1); k = (l > np.percentile(l, 55)) & (q.max(1) < 248); (V.append(np.median(q[k], 0)) if k.sum() > 50 else None)
    return np.median(V, 0) if V else None


def al_blanco(L, C, log=None, loza=None):
    """el color de verdad de las piezas: si la más clara sale casi blanca en alguna pared, o del mismo tono que la loza del baño, es blanca, y lo que tiene de más es de la bombilla o de la mampara → C corregido"""
    po = {}
    for p in L:
        if not p["cen"] and p["k"] == 0 and p["quieta"] > 0.9 and p["lejos"] < 2.5 and not p["quemada"]: po.setdefault(p["n"], []).append(p["base"])
    X = [(float(np.ptp(np.median(v, 0))), np.median(v, 0), f"en {n}: {np.exp(np.median(v, 0)).round().astype(int).tolist()}") for n, v in po.items() if len(v) >= 3]; X = [q for q in X if q[0] <= 0.13]
    if loza is not None: r = C[0] - np.log(np.maximum(np.asarray(loza, float), 5)); X += [(float(np.ptp(r)), r, f"como la loza, {[int(v) for v in loza]}")] if np.ptp(r) <= 0.10 else []
    if not X: return C
    sat, m, de = min(X, key=lambda q: q[0]); d = (m - m.mean()) * 0.6 + math.log(232.0) - C[0]
    if log: log(f"la pieza clara es blanca ({de}): las piezas, {np.exp(C + d).round().astype(int).tolist()}")
    return C + d


def junta(L, R, px):
    """(ancho en metros, cuánto más oscura es que la pieza en cada color, en logaritmo): de lo que falta de luz en los bordes de las piezas"""
    A = []
    for p in L:
        if p["cen"] or p["quieta"] < 0.9 or p["lados"] < 4 or p["ok"].mean() < 0.97 or p.get("lejos", 9) > 2: continue
        l = np.log(np.maximum(p["im"], 4)); h, w = l.shape[:2]; k = max(3, int(0.011 * px)); y, x = slice(int(.2 * h), int(.8 * h)), slice(int(.2 * w), int(.8 * w)); f = l[y].mean(0); g_ = l[:, x].mean(1)
        for q in (f, g_): b = 0.5 * (q[k:2 * k].mean(0) + q[-2 * k:-k].mean(0)); A.append(((b - q[:k]).sum(0) + (b - q[-k:]).sum(0)) / px)
    if len(A) < 6: return 0.0025, np.array([0.35, 0.35, 0.35]) * (-1 if R["claras"] else 1)
    a = np.median(A, 0); an = float(np.clip(abs(a.mean()) / 0.55, 0.0015, 0.006)); return an, np.clip(a / an, -0.5, 1.4)


def montar(T, R, B, bib, cen, sueltas, C, ju, largo, alto, f, px=460, semilla=0):
    """la pared entera, pieza a pieza → (foto, dónde hay junta). T: clases (filas × columnas); f: dónde empieza la columna 0 en las filas pares"""
    import cv2
    W, H = int(round(largo * px)), int(round(alto * px)); O = np.full((H, W, 3), np.exp(C[0]), np.float32); m = np.zeros((H, W), np.float32); rn = np.random.default_rng(semilla); an = R["an"]; an_j, de = ju; bo = max(2, int(round(0.006 * px))); medio = np.exp(C.mean(0) - de)
    for r, (z0, z1, es) in enumerate(B):
        y0, y1 = int(round((alto - z1) * px)), int(round((alto - z0) * px)); f_ = f + (r % 2) * R.get("sh", 0.0) * an - (an if R.get("sh") else 0.0)
        if y1 <= 0 or y0 >= H or y1 - y0 < 2: continue
        a, b = max(0, y0), min(H, y1); X = []
        for c in range(int((largo - f_) / an) + 1):
            x0, x1 = int(round((f_ + c * an) * px)), int(round((f_ + (c + 1) * an) * px)); X += [(f_ + c * an) * px, (f_ + (c + 1) * an) * px]
            if x1 <= 0 or x0 >= W or x1 - x0 < 2: continue
            k = max(0, int(T[r, min(c, T.shape[1] - 1)])); F = cen if es else bib[k]; q = sueltas.get((r, c)) if not es and not R.get("sh") else None
            if q is None: q = F[int(rn.integers(len(F)))] if F else np.broadcast_to(np.exp(C[k]).astype(np.float32), (8, 8, 3))
            q = cv2.resize(np.ascontiguousarray(q, np.float32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if q.shape[0] > y1 - y0 else cv2.INTER_CUBIC) * (1 + 0.012 * float(rn.normal())); u, v = max(0, x0), min(W, x1); O[a:b, u:v] = q[a - y0:b - y0, u - x0:v - x0]
        for x in sorted(set(X)):                                              # la orilla de cada foto trae su media junta, borrosa y no siempre en su sitio: se repinta con lo de al lado y encima va la junta entera, recta
            i, j, k = int(x) - bo, int(x) + bo + 1, int(x)
            if j <= 0 or i >= W: continue
            iz, dr = O[a:b, i - 1:i].copy() if i > 0 else None, O[a:b, j:j + 1].copy() if j < W else None; iz, dr = iz if iz is not None else dr, dr if dr is not None else iz
            if iz is None: continue
            O[a:b, max(0, i):max(0, min(W, k + 1))] = iz; O[a:b, max(0, k + 1):min(W, j)] = dr; m[a:b] = np.maximum(m[a:b], np.clip(0.5 * an_j * px + 0.5 - np.abs(np.arange(W) + 0.5 - x), 0, 1)[None, :])
    for z in sorted({z for q in B for z in q[:2]}):
        y = (alto - z) * px; i, j, k = int(y) - bo, int(y) + bo + 1, int(y)
        if j <= 0 or i >= H: continue
        ar, ab = O[i - 1].copy() if i > 0 else None, O[j].copy() if j < H else None; ar, ab = ar if ar is not None else ab, ab if ab is not None else ar
        if ar is None: continue
        O[max(0, i):max(0, min(H, k + 1))] = ar[None]; O[max(0, k + 1):min(H, j)] = ab[None]; m = np.maximum(m, np.clip(0.5 * an_j * px + 0.5 - np.abs(np.arange(H) + 0.5 - y), 0, 1)[:, None])
    return np.clip(O * (1 - m[..., None]) + medio.astype(np.float32) * m[..., None], 0, 252).astype(np.uint8), m


def _generica(t, q, color, ju, an, al, sh):
    """la pieza lisa de siempre, con su medida (y corrida, si va a rompejuntas)"""
    from PIL import Image
    import azulejo_fotos
    T = azulejo_fotos.pieza_lisa(color, ju, an, al); T = np.concatenate([np.roll(T, T.shape[1] // 2, 1), T], 0) if sh else T; Image.fromarray(T).save(t.ruta("texturas", "alicatado_liso.png")); q.update(img="alicatado_liso.png", ancho=round(an, 4), alto=round(al * (2 if sh else 1), 4))


def por_alturas(PA, H, px, paso=0.02):
    """el tono de cada altura con todas las paredes a la vez → (dónde cambia de color, tono de abajo, tono de arriba) o (None, tono, tono) si es de uno solo. Los tonos, en logaritmos"""
    N = int(H / paso); V = np.full((N, 3), np.nan); W = np.zeros(N); L = {n: np.log(np.maximum(im.astype(np.float32), 6)) for n, (im, _) in PA.items()}
    for k in range(N):
        a, b = int((H - (k + 1) * paso) * px), int((H - k * paso) * px); q = np.concatenate([L[n][max(0, a):b][M[max(0, a):b]] for n, (_, M) in PA.items()] or [np.zeros((0, 3))])
        if len(q) > 0.25 * px * max(1, b - a): V[k] = np.median(q, 0); W[k] = min(len(q), 1.5 * px * max(1, b - a))
    ok = np.isfinite(V[:, 0])
    if ok.sum() < 20: return None
    z = (np.arange(N) + 0.5) * paso; me = None; md = lambda i: np.median(V[i], 0)
    for k in range(int(0.5 / paso), int(min(H - 0.35, 1.9) / paso)):
        i, j = ok & (np.arange(N) < k), ok & (np.arange(N) >= k)
        if i.sum() * paso < 0.25 or j.sum() * paso < 0.25: continue
        e = sum(float((np.abs(V[q] - md(q)).max(1) * W[q]).sum()) for q in (i, j)) / W[ok].sum()
        if me is None or e < me[0]: me = (e, k * paso, md(i), md(j))
    uno = md(ok); eu = float((np.abs(V[ok] - uno).max(1) * W[ok]).sum() / W[ok].sum())
    return (me[1], me[2], me[3]) if me and np.abs(me[2] - me[3]).max() > 0.40 and me[0] < 0.55 * eu else (None, uno, uno)


def _mas_repetido(PA, H, px, z0, z1, si_no, d=0.14):
    """el tono (en logaritmos) que más sale entre dos alturas: con el inodoro, los botes y las sombras delante, la mediana se queda a medio camino. Si la mediana ya tira a un color, lo blanco cuenta poco: es la loza"""
    P = []
    for im, M in PA.values():
        a, b = max(0, int((H - z1) * px)), int((H - z0) * px); q = im[a:b][M[a:b]]; P.append(q[::max(1, len(q) // 20000)])
    P = np.concatenate(P) if P else np.zeros((0, 3))
    if len(P) < 500: return si_no
    L = np.log(np.maximum(P.astype(float), 6)); C = np.c_[L.mean(1) * 0.5, L[:, 0] - L[:, 1], L[:, 1] - L[:, 2]]; k = np.round(C / d).astype(int); u, i, n = np.unique(k, axis=0, return_inverse=True, return_counts=True); i = np.ravel(i); s_ = np.array([si_no.mean() * 0.5, si_no[0] - si_no[1], si_no[1] - si_no[2]]); no = n * (1.0 if np.abs(s_[1:]).max() < 0.2 else np.clip(np.abs(u[:, 1:] * d).max(1) / 0.5, 0.05, 1.0)); c = C[i == no.argmax()].mean(0); j = np.abs(C - c).max(1) < d
    return np.median(L[j], 0)


def a_franjas(t, esc, PA, WA, H, PX, columna=8.0):
    """(31 dic) un azulejo grande con brillos (47430543): las juntas de pie se ven como en ningún otro (nota 10; los demás, 5,4) y las tumbadas no. Con las columnas medidas, el tono de cada altura y la cenefa de la foto se monta la pared → en cuántas"""
    from PIL import Image
    me = None
    for cl in (0, 1):
        C = columnas({n: perfil(r[cl], r[2], PX, 1, 0.25) for n, r in ((n, rayas(im, M, PX, 1)) for n, (im, M) in PA.items())})
        if C and C["nota"] >= columna and sum(v >= 4 for v in C["n"].values()) >= 2 and (me is None or C["nota"] > me[0]["nota"]): me = (C, cl)
    if not me: return 0
    C, cl = me; PT = {n: q for n, q in PA.items() if C["n"].get(n, 0) >= 4}; Z = por_alturas(PT, H, PX)      # los tonos, solo de donde se ven las juntas: la pared de la puerta metía el color de la madera
    if not Z: return 0
    zc, ba, ar = Z; an = C["an"]; ce = cenefa({n: movida(*PA[n], PX, an, C["f"].get(n, 0.0)) for n in PA}, H) if zc else {}; tira = None; hc = 0.0; z0 = zc
    ce = {n: q for n, q in ce.items() if abs((q[0] + q[1]) / 2 - zc) < 0.16}
    if ce:
        z0, z2 = float(np.median([q[0] for q in ce.values()])), float(np.median([q[1] for q in ce.values()])); hc = z2 - z0; n = max(ce, key=lambda n: PA[n][1][int((H - ce[n][1]) * PX):int((H - ce[n][0]) * PX)].mean()); im, M = PA[n]; a, b = int((H - ce[n][1]) * PX), int((H - ce[n][0]) * PX); v = M[a:b].mean(0) > 0.97; l, k = ndimage.label(v)
        if k: s = max(ndimage.find_objects(l), key=lambda q: q[0].stop - q[0].start)[0]; tira = im[a:b, s] if s.stop - s.start > 0.35 * PX else None
        if tira is not None: tira = np.asarray(Image.fromarray(np.ascontiguousarray(tira)).resize((tira.shape[1], max(4, int(hc * PX))), Image.LANCZOS)); tira = np.concatenate([tira, tira[:, ::-1]], 1)
        else: hc = 0.0; z0 = zc
    ba, ar = _mas_repetido(PT, H, PX, 0.05, (z0 or H) - 0.06, ba), _mas_repetido(PT, H, PX, (z0 or 0) + hc + 0.12, H - 0.05, ar)
    x = z0 or H; f = max(1, round(x / (1.6 * an))); al = x / f; ju = np.array([0.60, 0.60, 0.60]) if cl == 0 else np.array([1.25, 1.25, 1.25]); rng = np.random.RandomState(7); n_ = 0
    for n, (w, L) in WA.items():
        h, wi = int(H * PX), int(L * PX); O = np.zeros((h, wi, 3), np.float32); m = np.zeros((h, wi), bool); X = np.arange(C["f"].get(n, 0.0) % an - an, L + an, an); g_ = max(1, int(0.0022 * PX))
        zs = [k * al for k in range(f + 1)] + ([] if not z0 else [z0 + hc + k * al for k in range(int((H - z0 - hc) / al) + 2)]); zs = sorted({round(q, 3) for q in zs})
        for i, q in enumerate(zs[:-1]):
            a, b = int(np.clip(h - zs[i + 1] * PX, 0, h)), int(np.clip(h - q * PX, 0, h)); c = ba if z0 is None or (q + zs[i + 1]) / 2 < z0 else ar
            if b <= a: continue
            for x0 in X: O[a:b, max(0, int(x0 * PX)):max(0, int((x0 + an) * PX))] = np.exp(c + rng.normal(0, 0.022))
            m[max(0, b - g_):b + g_] = True
        for x0 in X: m[:, max(0, int(x0 * PX) - g_):max(0, int(x0 * PX) + g_)] = True
        O[m] *= ju
        if tira is not None: a = int(h - (z0 + hc) * PX); k = tira.shape[0]; k = min(k, h - a); O[a:a + k] = np.tile(tira, (1, wi // tira.shape[1] + 1, 1))[:k, :wi]; m[a:a + k] = False
        nm = f"azulejo_{n}.jpg"; Image.fromarray(np.clip(O, 0, 255).astype(np.uint8)).save(t.ruta("texturas", nm), quality=93); Image.fromarray((255 * (1 - m)).astype(np.uint8)).save(t.ruta("texturas", f"azulejo_{n}_relieve.png"))
        w["alicatado"] = dict(clase="azulejo", por_fotos=True, por_juntas=True, medida=True, u0=0.0, u1=round(L, 3), z1=round(H, 3), pieza=[round(an, 4), round(al, 4)], img=nm, relieve=f"azulejo_{n}_relieve.png", ancho=round(L, 4), alto=round(H, 4), fu=0.0, fz=0.0, sh=0.0, corrido=0.0, propio=True, lisa=False, al_blanco=False, visto=0, color=[int(v) for v in np.exp(ar)], junta=[int(v) for v in np.clip(np.exp(ar) * ju, 10, 245)]); n_ += 1
    t.log(f"azulejo a franjas: juntas de pie cada {100 * an:.1f} cm (nota {C['nota']:.1f}); " + (f"{np.exp(ba).astype(int).tolist()} hasta {z0:.2f} m y {np.exp(ar).astype(int).tolist()} por encima" + (f", con su cenefa de {100 * hc:.0f} cm" if tira is not None else "") if z0 else f"todo {np.exp(ar).astype(int).tolist()}") + f"; en {n_} paredes"); return n_


def poner(t, esc, cams, Q, z1, PX=320):
    """Q: {pared: (w, palmos)} las que ya se sabe que llevan azulejo (azulejo_fotos); vacío, si de cerca no lo parecía → en cuántas paredes lo deja puesto con sus juntas de verdad. Si se ven bastantes piezas, la pared se monta pieza a pieza con sus fotos; si no, solo se corrige la medida y dónde caen las juntas"""
    import geometria as g
    from PIL import Image
    H = float(esc["medidas"]["alto"]); PA, WA = {}, {}; ta = g.estorban(esc["objetos"])
    for w in esc["paredes"]:
        a = np.array(w["a"], float); v = np.array(w["b"], float) - a; L = float(np.hypot(*v))
        if L < 0.45: continue
        e = v / L; im, _ = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), L, H, normal=np.array([e[1], -e[0], 0.0]), px_m=PX, max_cams=10, tapan=ta); M = g.ULTIMA_MASCARA.copy(); WA[w["nombre"]] = (w, L)
        for q in (w.get("ventanas") or []) + (w.get("puertas") or []) + (w.get("cuadros") or []): M[max(0, int((H - q.get("z1", 2.0) - 0.03) * PX)):max(0, int((H - max(0, q.get("z0", 0) - 0.03)) * PX)), max(0, int((q["u0"] - 0.03) * PX)):max(0, int((q["u1"] + 0.03) * PX))] = False
        if M.mean() > 0.02: PA[w["nombre"]] = (im, M)
    seguro = bool(Q); R = rejilla(PA, PX, H, t.log, claro=(4.3, 3.2) if seguro else (4.6, 3.3)) if PA else None      # si de cerca no parecía azulejo, las juntas tienen que verse mejor (y luego tiene que haber una pared con piezas enteras)
    if R is None and PA and CFG.get("azulejo_a_franjas", True):
        n = a_franjas(t, esc, PA, WA, H, PX)
        if n: return n
    if R is None: t.log("azulejo: no se le ven las juntas lo bastante para saber cómo va"); return 0
    P, B, CO, CU = piezas(PA, R, PX, H); C = clases(P); an, al, sh = R["an"], R["al"], R["sh"]; fz = float(B[0][0]) % (al * (2 if sh else 1))
    bien = [n for n, (si, vi) in CU.items() if si >= 4 and si >= 0.2 * vi]      # las paredes en las que se ven piezas con su junta alrededor
    if not bien and not seguro: t.log("azulejo: hay rayas, pero ninguna pared con piezas"); return 0
    mod = dict(next(iter(Q.values()))[0]["alicatado"]) if seguro else dict(clase="azulejo", lisa=True, u0=0.0, sh=0.0, por_fotos=True, por_juntas=True); mas = [n for n in bien if n not in Q]; menos = [n for n in Q if bien and n in CU and CU[n][1] >= 15 and CU[n][0] <= 1]; Q = dict(Q)
    for n in menos: Q.pop(n)[0].pop("alicatado", None)                        # de cerca lo parecía, pero en quince piezas a la vista no hay ni una junta: es pintura
    for n in mas: w, L = WA[n]; w["alicatado"] = dict(mod, u0=0.0, u1=round(L, 3)); Q[n] = (w, None)
    if not seguro:
        cc = np.median([np.exp(p["base"]) for p in P if not p["cen"] and p["n"] in bien] or [[215, 212, 205]], 0); ju_ = junta(P, R, PX)
        for n in Q: Q[n][0]["alicatado"].update(color=[int(v) for v in cc], junta=[int(v) for v in np.clip(cc * np.exp(-ju_[1]), 15, 245)])
        z1 = H
    if mas or menos: t.log("azulejo, por sus juntas: " + "; ".join(q for q in ("también " + ", ".join(mas) if mas else "", "no es de azulejo " + ", ".join(menos) if menos else "") if q))
    buenas = [p for p in P if p["cen"] or p["quieta"] > 0.8 and p.get("lejos", 9) < 3]; no = {n: sum(p["n"] == n for p in buenas) for n in PA}; z = [B[r][1] for r in range(len(B)) if sum(p["r"] == r for p in buenas) >= 3]; z1 = max([z1] + [q for q in z if q < H + 0.1]); z1 = H if z1 > H - 0.22 else z1; f = {n: float(np.median([x - c * an for c, x in enumerate(CO[n])])) for n in CO}
    for n, (w, _) in Q.items(): w["alicatado"].update(pieza=[round(an, 4), round(al, 4)], z1=round(z1, 3), fu=round(f.get(n, 0.0) % an, 4), fz=round(fz, 4), sh=0.0, corrido=sh, medida=True)
    if C is None or sum(p["quieta"] > 0.93 and p["lejos"] < 2.5 and p["ok"].mean() > 0.9 and not p["quemada"] for p in P if not p["cen"]) < 6:
        for n, (w, _) in Q.items(): _generica(t, w["alicatado"], w["alicatado"]["color"], w["alicatado"]["junta"], an, al, sh)
        t.log(f"azulejo: solo {len(P)} piezas a la vista; la pieza lisa, con su medida"); return len(Q)
    DI = dibujos(P, C); t.log(f"azulejo: {len(P)} piezas a la vista, de {len(C)} colores {np.exp(C).round().astype(int).tolist()}, {len(DI)} con dibujo suelto")
    T, ac, modo = reparto(P, CO, len(B), C, t.log)
    if modo == "sin orden" and min(math.sqrt(float(_lejos(C[i] - C[j]))) for i in range(len(C)) for j in range(i)) < 7: C = clases(P, kmax=1); T, ac, modo = reparto(P, CO, len(B), C); t.log("  dos colores que casi son el mismo y van sin orden: son las aguas de la pieza, todas iguales")
    C2 = al_blanco(P, C, t.log, color_de_la_loza(t, esc)); de = C2 - C; bib, cen = biblioteca(P, C); ju = junta(P, R, PX); k = 0; bib = [[q * np.exp(de[i]) for q in v] for i, v in enumerate(bib)]; cen = [q * np.exp(de[0]) for q in cen]
    for i, (n, (w, _)) in enumerate(Q.items()):
        L = WA[n][1] if n in WA else float(np.hypot(*(np.array(w["b"], float) - np.array(w["a"], float))))
        if n not in T: T[n] = _pared_sin_ver(int(L / an) + 3, T); f[n] = -an
        su = {(p["r"], p["c"]): _suelta(p, bib[p["k"]][0]) for p in DI if p["n"] == n and bib[p["k"]]}; O, m = montar(T[n], R, B, bib, cen, su, C2, ju, L, z1, f[n], semilla=i); nm = f"azulejo_{n}.jpg"; Image.fromarray(O).save(t.ruta("texturas", nm), quality=93); Image.fromarray((255 * (1 - m)).astype(np.uint8)).save(t.ruta("texturas", f"azulejo_{n}_relieve.png"))
        w["alicatado"].update(img=nm, relieve=f"azulejo_{n}_relieve.png", ancho=round(L, 4), alto=round(z1, 4), fu=0.0, fz=0.0, sh=0.0, propio=True, lisa=False, al_blanco=bool(np.abs(de).max() > 0), visto=no.get(n, 0), color=[int(v) for v in np.median(O.reshape(-1, 3), 0)], junta=[int(v) for v in np.clip(np.exp(C2.mean(0) - ju[1]), 10, 245)]); k += 1
    t.log(f"azulejo pieza a pieza: {k} paredes, con {', '.join(str(len(q)) for q in bib)} fotos de cada clase" + (f" y {len(cen)} de la cenefa" if cen else "") + f"; junta de {1000 * ju[0]:.1f} mm"); return k


def _pared_sin_ver(m, T):
    """una pared que no se ve: las mismas filas y columnas que la que más se parece a las demás"""
    t = max(T.values(), key=lambda q: q.shape[1]); return np.concatenate([t] * (m // t.shape[1] + 1), 1)[:, :m]
