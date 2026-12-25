"""(25 dic) Cómo se apoya en el suelo cada mueble. Todos salían con el mismo zócalo metido hacia dentro, y en las casas las mesillas tienen patas, las cómodas antiguas, pies recortados, y los aparadores, un hueco debajo por donde se ve el suelo.
Se endereza la tira de abajo de su frente, se recorta la silueta del mueble y se mide hasta dónde baja en cada punto: con ese contorno se dibuja (modelos_bases.py)."""
import numpy as np
import geometria as g
from comun import CFG

PX = 260


def tira(cams, o, tapan=None):
    """el frente enderezado, de 5 cm por debajo del suelo hacia arriba → (foto, lo que se ve, ancho del margen en metros, alto mirado)"""
    b = o["caja"]; c = g.cara(b, o.get("frente") or "y0"); al = float(min(0.55, max(0.30, 0.75 * (b["z1"] - b["z0"])))); mg = 0.08
    im, cob = g.textura_nitida(cams, np.array([*c[0][:2], -0.05]) - c[1] * mg, c[1], c[2], c[3] + 2 * mg, al + 0.05, c[5], px_m=PX, margen=0.10, tapan=tapan)
    return (im, g.ULTIMA_MASCARA.copy(), mg, al, float(c[3])) if cob > 0.4 else None


def cantos(M, mg, an):
    """de qué columna a qué columna va el mueble de verdad (la caja sobra o falta unos centímetros por los lados), a un palmo del suelo"""
    h, w = M.shape; y0 = h - int(round(0.05 * PX)); f = M[max(0, y0 - int(0.32 * PX)):y0 - int(0.17 * PX)]; c = f.mean(0) > 0.8 if len(f) else np.zeros(w, bool); a, b = int(mg * PX), int((mg + an) * PX); t = int(0.07 * PX)
    if c[a:b].mean() < 0.6: return a, b
    iz = next((x for x in range(max(0, a - t), a + t) if c[x:x + 6].all()), a); de = next((x for x in range(min(w, b + t), b - t, -1) if c[max(0, x - 6):x].all()), b); return (iz if iz > a - t else a), (de if de < b + t and de < w - 2 else b)


def contorno(M, vista, x0, x1, n=48):
    """M: la silueta del mueble en la tira (abajo, el suelo) → [alto sobre el suelo en cada una de las n columnas del frente] (nan: no se ve)"""
    h, w = M.shape; out = np.full(n, np.nan); y0 = h - int(round(0.05 * PX))      # la fila del suelo
    for i in range(n):
        x = int(x0 + (x1 - x0) * (i + 0.5) / n)
        if not 0 <= x < w: continue
        k = slice(max(0, x - 2), min(w, x + 3)); c = M[:, k].mean(1) > 0.5
        if vista[max(0, y0 - int(0.12 * PX)):y0, k].mean() < 0.6 or not c[:int(0.6 * h)].any(): continue      # tapado por otra cosa, o la silueta ni sube
        f = np.flatnonzero(c)[-1]; out[i] = max(0.0, (y0 - 1 - f) / PX)
    return out


def hueco_de_verdad(im, H, x0, x1):
    """¿lo de debajo del contorno es otra cosa (el suelo, la sombra) y no la madera del propio mueble? Se compara su color con el del mueble justo encima"""
    h = im.shape[0]; y0 = h - int(round(0.05 * PX)); n = len(H); A, B = [], []
    for i in range(int(0.2 * n), int(0.8 * n)):
        if not np.isfinite(H[i]) or H[i] < 0.03: continue
        x = int(x0 + (x1 - x0) * (i + 0.5) / n); y = y0 - int(H[i] * PX); A.append(im[y + 4:max(y + 5, y0 - 2), x].reshape(-1, 3)); B.append(im[max(0, y - int(0.045 * PX)):max(1, y - 5), x].reshape(-1, 3))
    if len(A) < 4: return 0.0
    a, b = np.concatenate(A).astype(float), np.concatenate(B).astype(float); return float(np.abs(np.median(a, 0) - np.median(b, 0)).max())


def leer(H, an, distinto=99.0):
    """H: el contorno; distinto: cuánto cambia el color por debajo de él → dict(tipo («patas», «patines», «suelo»), alto, pie (ancho de cada pie), perfil=[(parte del ancho, alto)]) o None si no está claro. Se hace simétrico: lo que tapa una silla en un lado se sabe por el otro"""
    n = len(H); ok = np.isfinite(H); R = H[::-1]; S = np.where(ok & np.isfinite(R), (H + R) / 2, np.where(ok, H, R))
    if np.isfinite(S).mean() < 0.75: return None
    S = np.interp(np.arange(n), np.flatnonzero(np.isfinite(S)), S[np.isfinite(S)]); dif = np.abs(H - R)[ok & ok[::-1]]
    if len(dif) > 8 and np.median(dif) > 0.035: return None                   # un lado no se parece al otro: ahí hay otra cosa
    from scipy import ndimage
    S = ndimage.median_filter(S, 3, mode="nearest"); medio = S[int(0.28 * n):int(0.72 * n)]; hueco = float(np.median(medio)); mx = float(np.percentile(S, 92))
    if mx < 0.028: return dict(tipo="suelo", alto=0.0)
    if S[:2].min() > 0.035 and S[2:5].min() > 0.035: return None             # ni las puntas llegan al suelo: la caja está mal puesta o las patas no se han visto
    if hueco < 0.035 or hueco > 0.32 or distinto < 22: return None
    pie = next((i for i in range(n // 2) if S[i] > 0.5 * hueco), n // 2) / n * an
    if pie > 0.30 * an and pie > 0.16: return None
    q = [(round((i + 0.5) / n, 4), round(float(v), 3)) for i, v in enumerate(S)]; borde = S[int(pie / an * n):int(0.5 * n)]; curva = float(np.percentile(np.abs(borde - hueco), 80)) if len(borde) else 0.0
    return dict(tipo="patas" if curva < 0.014 and pie < 0.09 else "patines", alto=round(hueco, 3), pie=round(max(0.025, pie), 3), perfil=q)


def mirar(t, objs, cams, tipos=("mueble_bajo", "armario", "estanteria", "mesita")):
    """→ {id: base} de los muebles que se apoyan en el suelo"""
    import siluetas
    C, I, B = [], [], []
    for o in objs:
        b = o["caja"]
        if o["tipo"] not in tipos or o.get("bajo_encimera") or o.get("isla") or o.get("de_cocina") or b["z0"] > 0.16 or b["z1"] - b["z0"] < 0.28 or any(p.get("tipo") == "espejo" for p in o.get("paneles") or []): continue
        r = tira(cams, o, g.estorban([q for q in objs if q["caja"]["z0"] < 0.4], menos=(o,)) if CFG.get("tapan_muebles", True) else None)
        if r is None: continue
        im, v, mg, al, an = r; h, w = im.shape[:2]; C.append((o, r)); I.append(im); B.append((int(0.6 * mg * PX), 0, w - int(0.6 * mg * PX), h - int(0.045 * PX)))
    if not C: return {}
    abajo = [[(w_ * im.shape[1], im.shape[0] - int(0.075 * PX)) for w_ in (0.5, 0.36, 0.64)] for im in I]; mirar.vistas = []; out = {}
    for (o, (im, v, mg, al, an)), m1, m2 in zip(C, siluetas.mascaras(I, B, lado=480, por=2), siluetas.mascaras(I, B, lado=480, por=2, menos=abajo)):      # como sale, y diciéndole que lo de abajo, en medio, no es del mueble
        me = None
        for m in (m1.astype(bool), m2.astype(bool)):
            x0, x1 = cantos(m, mg, an); H = contorno(m, v, x0, x1); di = hueco_de_verdad(im, H, x0, x1); q = leer(H, (x1 - x0) / PX, di)
            if me is None or q and q["tipo"] != "suelo" and di > 22 and (not me[0] or me[0]["tipo"] == "suelo"): me = (q, m, H, di, x0, x1)
        q, m, H, di, x0, x1 = me; mirar.vistas.append((o, im, m, H, q, x0, x1, di))
        if q: out[o["id"]] = q
    return out


def poner(t, objs, cams):
    R = mirar(t, objs, cams)
    for o in objs:
        q = R.get(o["id"])
        if q: o["base"] = q
    if R: t.log("cómo se apoyan los muebles: " + "; ".join(f"{o.get('nombre')} {'hasta el suelo' if o['base']['tipo'] == 'suelo' else ('patas' if o['base']['tipo'] == 'patas' else 'pies recortados') + ' de ' + format(100 * o['base']['alto'], '.0f') + ' cm'}" for o in objs if o.get("base")))
    return len(R)
