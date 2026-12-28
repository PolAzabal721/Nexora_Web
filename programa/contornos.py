"""(26 dic) Los espejos que no son un rectángulo ni un círculo: de arco, octogonales, venecianos con su remate, de esquinas cortadas… Todos salían como un cuadro de cuatro lados.
La forma sale de su silueta en la pared enderezada (SAM). Un espejo es igual por los dos lados: de cada altura se guarda el medio ancho, así un brillo o un candelabro que tape un lado no lo deforma."""
import numpy as np
from scipy import ndimage


def eje(M):
    """por dónde pasa el eje de simetría → columna (con medios), y cuánto casan los dos lados (0 a 1)"""
    x = np.where(M.any(0))[0]; c0 = (x[0] + x[-1]) / 2; me = (0.0, c0); w = M.shape[1]
    for d in np.arange(-0.10, 0.1001, 0.01) * (x[-1] - x[0]):
        c = c0 + d; i = np.arange(w); j = np.round(2 * c - i).astype(int); ok = (j >= 0) & (j < w); E = np.zeros_like(M); E[:, i[ok]] = M[:, j[ok]]; s = (M & E).sum() / max(1, (M | E).sum())
        if s > me[0]: me = (float(s), c)
    return me[1], me[0]


def perfil(M, px, junta=0.004):
    """M: la silueta (fila 0 arriba) → (centro, abajo y alto en metros desde el pie de la imagen, [(altura de 0 a 1, medio ancho en metros)], cuánto casan los dos lados, cuánto llena su rectángulo) o None"""
    L, n = ndimage.label(ndimage.binary_opening(M, iterations=max(1, int(0.004 * px))))
    if not n: return None
    t = ndimage.sum(M, L, range(1, n + 1)); M = ndimage.binary_fill_holes(L == 1 + int(np.argmax(t))); f = np.where(M.any(1))[0]
    if len(f) < 0.15 * px: return None
    c, s = eje(M); F = []
    for y in range(f[0], f[-1] + 1):
        x = np.where(M[y])[0]
        if len(x) == 0: F.append(0.0); continue
        F.append((max(0.0, c - x[0]) + max(0.0, x[-1] - c)) / 2 + 0.5)
    F = np.array(F); k = max(3, int(0.010 * px) | 1); F = ndimage.median_filter(F, k); al = len(F); lleno = float(F.sum() / max(1e-6, F.max() * al)); P = [(1 - (i + 0.5) / al, F[i] / px) for i in range(al)][::-1]
    return dict(centro=float(c / px), z0=(M.shape[0] - 1 - f[-1]) / px, alto=al / px, puntos=_simple(P, al / px, junta), igual=round(s, 3), lleno=round(lleno, 3))


def _simple(P, alto, junta):
    """los puntos justos del perfil (Douglas-Peucker, en metros)"""
    Q = np.array([(a * alto, b) for a, b in P]); K = {0, len(Q) - 1}; pila = [(0, len(Q) - 1)]
    while pila:
        a, b = pila.pop()
        if b - a < 2: continue
        d = Q[b] - Q[a]; L = float(np.hypot(*d)); r = Q[a:b + 1] - Q[a]; e = np.abs(d[0] * r[:, 1] - d[1] * r[:, 0]) / L if L > 1e-9 else np.hypot(r[:, 0], r[:, 1]); i = int(np.argmax(e))
        if e[i] > junta: K.add(a + i); pila += [(a, a + i), (a + i, b)]
    return [(round(float(Q[i, 0] / alto), 4), round(float(Q[i, 1]), 4)) for i in sorted(K)]


def del_espejo(im, px, m, vista=None, silueta=None):
    """im: el trozo de pared con el espejo y m metros de margen → el perfil si de verdad tiene otra forma, o None (un rectángulo, o no se distingue)"""
    if silueta is None:
        import telas
        silueta = telas.silueta
    h, w = im.shape[:2]; b = int(m * px); M = silueta(np.ascontiguousarray(im), (b, b, w - b, h - b))
    if vista is not None: M = M & (vista | ndimage.binary_dilation(M & vista, iterations=int(0.02 * px)))
    p = perfil(M, px)
    if p is None: return None
    an = 2 * max(q[1] for q in p["puntos"]); bien = an > 0.6 * (w / px - 2 * m) and p["alto"] > 0.6 * (h / px - 2 * m); return p if bien and p["igual"] > 0.84 and 0.55 < p["lleno"] < 0.955 else None


def marco_de(p, an):
    """el mismo perfil, metido «an» metros hacia dentro: donde empieza el cristal → [(altura en metros desde abajo, medio ancho)]"""
    al, P = p["alto"], p["puntos"]; n = 400; z = (np.arange(n) + 0.5) / n; w = np.interp(z, [a for a, _ in P], [b for _, b in P]); px = n / al; W = int(max(w) * px) + 3; x = (np.arange(W) + 0.5) / px; M = x[None] < w[:, None]; M = np.concatenate([M[:, ::-1], M], 1); M = np.pad(M, 2); D = ndimage.distance_transform_edt(M) / px; I = (D > an)[2:-2, 2:-2]
    f = np.where(I.any(1))[0]
    if len(f) < 10: return None
    b = I[f[0]:f[-1] + 1].sum(1) / 2 / px; T = _simple([((i + 0.5) / len(b), float(v)) for i, v in enumerate(b)], len(b) / px, 0.003); return [(round(f[0] / px + a * len(b) / px, 4), v) for a, v in T]
