"""(25 dic) El azulejo liso de un baño, mirado palmo a palmo en las fotos sueltas. alicatado.py busca el dibujo que se repite en la pared enderezada, y en un baño pequeño no lo encuentra: se ve a trozos entre el lavabo, la cortina y las
estanterías, y la junta de un azulejo blanco casi no se nota. Aquí cada palmo de pared se mira en la foto que mejor lo ve y SigLIP dice si es azulejo, pintura u otra cosa. Con eso se sabe en qué paredes hay y hasta qué altura; el tamaño de la
pieza sale de lo que se repite en todos los trozos a la vez (sin necesidad de que casen entre ellos) y, si no se ve, la medida corriente."""
import math, os
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

PASO = 0.30
PARCHE = {"azulejo": ["a wall covered with ceramic tiles and grout lines", "white bathroom wall tiles", "a tiled shower wall", "glossy square wall tiles"], "pintura": ["a plain painted wall", "a smooth wall without tiles", "a wall and a ceiling corner"],
          "cosa": ["a shower curtain", "a window", "a door", "a bathtub", "a shelf with bathroom products", "a mirror", "a towel", "a piece of furniture", "a toilet", "a washbasin", "a radiator", "a picture on a wall"], "suelo": ["a tiled floor"]}
FOTO = {"si": ["a bathroom with tiled walls", "a shower with wall tiles", "a kitchen with tiled walls"], "no": ["a room with painted walls", "a bedroom", "a living room", "a hallway", "a close-up of an object", "a photo of the floor", "a photo of the ceiling"]}
COLOR = {"blanco": ["white wall tiles", "glossy white bathroom tiles"], "crema": ["cream wall tiles", "beige wall tiles"], "gris": ["grey wall tiles"], "azul": ["blue wall tiles"], "verde": ["green wall tiles"], "negro": ["black wall tiles", "dark grey wall tiles"], "marron": ["brown wall tiles"], "marmol": ["marble wall tiles"], "dibujo": ["patterned wall tiles", "colorful mosaic wall tiles"]}


def _pared(w): a = np.array(w["a"], float); v = np.array(w["b"], float) - a; L = float(np.hypot(*v)); e = v / max(1e-6, L); return a, e, np.array([e[1], -e[0], 0.0]), L


def celdas(w, H, paso=PASO):
    """los palmos de una pared → (nu, nz, centros 3D)"""
    a, e, _, L = _pared(w); nu, nz = max(1, int(round(L / paso))), max(1, int(round(H / paso))); U, Z = (np.arange(nu) + 0.5) * L / nu, (np.arange(nz) + 0.5) * H / nz; return nu, nz, np.array([[*(a + e * u), z] for z in Z for u in U])


def recortes(cams, paredes, H, tope=260, paso=PASO, lado=0.42):
    """de cada palmo de pared, la foto que mejor lo ve → [(pared, casilla, recorte)]"""
    import verificador as ve
    T = {}
    for w in paredes:
        a, e, n, L = _pared(w)
        if L < 0.45: continue
        nu, nz, X = celdas(w, H, paso); me = np.zeros(len(X)); qu = np.full(len(X), -1)
        for k, c in enumerate(cams):
            if (np.asarray(c.C) - X.mean(0)) @ n < 0.12: continue
            ok, u, v, _ = g.visibles(c, X, margen=0.05); c._prof = None; ok &= (u > 30) & (v > 30) & (u < c.w - 30) & (v < c.h - 30)
            if not ok.any(): continue
            D = X - np.asarray(c.C); d = np.linalg.norm(D, axis=1); s = np.where(ok, np.clip(np.abs(D @ n) / d - 0.15, 0, 1) ** 1.5 / (0.35 + d), 0); m = s > me; me[m] = s[m]; qu[m] = k
        T[w["nombre"]] = (w, me, qu, X)
    S = sorted(((float(me[i]), nm, i) for nm, (_, me, _, _) in T.items() for i in range(len(me)) if me[i] > 0.02), reverse=True)[:tope]; por = {}; R = []
    for _, nm, i in S: por.setdefault(int(T[nm][2][i]), []).append((nm, i))
    for k, L in sorted(por.items()):
        c = cams[k]; gi = ve.giro(c); im = np.asarray(Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB"))
        for nm, i in L:
            w, _, _, X = T[nm]; _, e, _, _ = _pared(w); h = lado / 2; Q = np.array([X[i] + np.array([*(e * a), b]) for a in (-h, h) for b in (-h, h)]); u, v, z = c.proyectar(Q)
            if (z <= 0.05).any(): continue
            r = [int(max(0, u.min())), int(max(0, v.min())), int(min(c.w, u.max())), int(min(c.h, v.max()))]
            if min(r[2] - r[0], r[3] - r[1]) < 40 or (r[2] - r[0]) * (r[3] - r[1]) < 0.55 * (u.max() - u.min()) * (v.max() - v.min()): continue
            R.append((nm, i, Image.fromarray(np.rot90(im[r[1]:r[3], r[0]:r[2]], gi).copy())))
    return R


def decidir(E, H, paso=PASO):
    """E: (nz, nu) con 1 azulejo, −1 pintura y 0 otra cosa o sin ver → dict(u0, u1, z1 (en partes de 0 a 1), si, no) o None. El azulejo va del suelo hasta una altura, y en un tramo de la pared"""
    nz, nu = E.shape; t, p = (E > 0).astype(float), (E < 0).astype(float); me = None
    for k in range(1, nz + 1):
        col = (t[:k] - p[:k]).sum(0) + 0.02; arr = (p[k:] - t[k:]).sum(0) if k < nz else np.zeros(nu)
        for a in range(nu):
            for b in range(a + 1, nu + 1):
                s = float(col[a:b].sum() + arr[a:b].sum() - (t.sum(0) - 0.5 * p.sum(0))[[i for i in range(nu) if i < a or i >= b]].sum())
                if me is None or s > me[0] + 1e-9: me = (s, k, a, b)
    _, k, a, b = me; si, no = float(t[:k, a:b].sum()), float(p[:k, a:b].sum())
    if si < 4 or si < 0.68 * (si + no): return None
    arriba = p[k:, a:b].sum() if k < nz else 0
    if k < nz and arriba < 1.5 or k >= nz - 1 and arriba < 3: k = nz          # si por encima no se ve pintura, llega al techo
    return dict(u0=a / nu, u1=b / nu, z1=k / nz, si=si, no=no)


def comprobar(t, esc, cams, mirar=None):
    """(26 dic) lo que encuentra alicatado.py (una cuadrícula que se repite), mirado también en las fotos sueltas: en una cocina, los listones del radiador y el canto de los armarios casaban con ella, y una pared pintada de naranja salía de azulejo.
    Donde los palmos que se ven son casi todos pintura, fuera → los nombres de las que se quitan"""
    H = float(esc["medidas"]["alto"]); W = [w for w in esc["paredes"] if w.get("alicatado") and not w["alicatado"].get("por_fotos")]; fuera = []; dice = []
    if not W: return fuera
    if mirar is None:
        import plantas, verificador
        K = list(PARCHE); R = recortes(cams, W, H, tope=180); P = plantas._por_foto(verificador._siglip(), [r[2] for r in R], PARCHE) if R else np.zeros((0, 4)); R = [(nm, i, float(p[K.index("azulejo")]), float(p[K.index("pintura")])) for (nm, i, _), p in zip(R, P)]
    else: R = mirar(W, H)
    bano = any(o["tipo"] in ("inodoro", "banera", "ducha") or o["tipo"] == "lavabo" and o.get("estilo") != "fregadero" for o in esc.get("objetos") or [])
    for w in W:
        q = w["alicatado"]; L = _pared(w)[3]; nu, nz, _ = celdas(w, H); si = no = 0
        for nm, i, a, b in R:
            u, z = (i % nu + 0.5) * L / nu, (i // nu + 0.5) * H / nz
            if nm == w["nombre"] and q["u0"] - 0.05 < u < q["u1"] + 0.05 and z < q["z1"]: si += a > 0.5; no += b > 0.5
        dice.append(f"{w['nombre']} {si} sí y {no} pintura")
        if no >= 3 and no > 1.5 * si or not bano and si < 2: fuera.append(w["nombre"]); w.pop("alicatado")
    t.log("azulejo comprobado palmo a palmo: " + ", ".join(dice) + (f"; fuera {', '.join(fuera)}" if fuera else "")); return fuera


def se_repite(P, px, dmin=0.07, dmax=0.62):
    """P: [(trozo de pared enderezado, dónde hay azulejo)] de fotos distintas → (ancho, alto) de la pieza en metros; None en lo que no se ve claro. Se suma lo que cada trozo se parece a sí mismo desplazado: da igual que no casen entre ellos"""
    import alicatado
    d = int(dmax * px) + 3; S = [0.0] * 4; peso = 0.0
    for im, m in P:
        m = ndimage.binary_erosion(m, iterations=2)
        if m.sum() < 0.06 * px * px: continue
        E, _ = alicatado.realce(im, m, px); h, w = m.shape; sz = (h + d, w + d); e = np.where(m, E, 0).astype(np.float32); u = m.astype(np.float32); F, G, F2 = np.fft.rfft2(e, sz), np.fft.rfft2(u, sz), np.fft.rfft2(e * e, sz)
        for k, z in enumerate((F * np.conj(F), G * np.conj(G), F2 * np.conj(G), G * np.conj(F2))): S[k] = S[k] + np.fft.irfft2(z, sz)[:d, :d].astype(np.float64)
        peso += float(m.sum())
    if peso == 0: return None, None, 0.0
    C = S[0] / np.maximum(np.sqrt(np.maximum(S[2] * S[3], 0)), 1e-3); C[S[1] < 0.03 * S[1].max()] = np.nan; out = []
    for f in (np.nanmean(C[:2], 0), np.nanmean(C[:, :2], 1)):
        f = np.where(np.isfinite(f), f, 0); f = ndimage.gaussian_filter1d(f, 0.004 * px); N = []
        for p in np.arange(dmin, dmax * 0.97, 0.002):
            K = [k for k in range(1, 7) if k * p < dmax]; pi = [max(f[max(0, int((k * p - 0.004) * px)):int((k * p + 0.004) * px) + 2]) for k in K]; va = [f[min(len(f) - 1, int((k - 0.5) * p * px))] for k in K] + [f[min(len(f) - 1, int((k - q) * p * px))] for k in K for q in (1 / 3, 2 / 3)]; N.append((float(np.mean(pi) - np.mean(va)) * min(1.0, 0.6 + 0.2 * len(K)), float(p)))
        m = max(N); out.append((next((q for q in N if q[0] >= 0.88 * m[0]), m), m))      # de los múltiplos, la pieza más pequeña
    r = [round(b[1], 3) if a[0] > 0.035 else None for (a, b) in ((o[0], o[0]) for o in out)]; return r[0], r[1], float(min(o[0][0] for o in out))


def pieza_lisa(color, junta, an, al, res=420, semilla=0):
    """una pieza lisa con su junta alrededor y un punto de brillo distinto en el borde → imagen"""
    H, W = int(round(al * res)), int(round(an * res)); yy, xx = np.mgrid[0:H, 0:W]; d = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)).astype(np.float32) / res; r = np.random.default_rng(semilla)
    o = ndimage.gaussian_filter(r.normal(0, 1, (H, W)), 0.02 * res, mode="wrap"); o = o / max(1e-6, np.abs(o).max()) * 1.6; T = np.array(color, np.float32)[None, None] + o[..., None]; b = np.clip(1 - (d - 0.0012) / 0.0022, 0, 1)[..., None]; T = T * (1 - 0.06 * b); j = (d < 0.0012)[..., None]
    return np.clip(np.where(j, np.array(junta, np.float32)[None, None], T), 0, 255).astype(np.uint8)


def poner(t, esc, cams, M=None, PX=250):
    """si alicatado.py no ha encontrado nada, y la casa tiene pinta de tener azulejo: lo apunta en w["alicatado"] como él → nº de paredes"""
    import plantas, verificador
    W = esc["paredes"]; H = float(esc["medidas"]["alto"])                    # (26 dic) el fregadero también es un «lavabo»: una cocina pasaba por baño, y con el canto de sus armarios salían juntas de azulejo en una pared pintada
    if any(w.get("alicatado") for w in W) or not cams: return 0
    bano = any(o["tipo"] in ("inodoro", "banera", "ducha") or o["tipo"] == "lavabo" and o.get("estilo") != "fregadero" for o in esc["objetos"]); M = M or verificador._siglip()
    I = [Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB") for c in cams[:: max(1, len(cams) // 24)]]; I = [Image.fromarray(np.rot90(np.asarray(i), verificador.giro(c)).copy()) for i, c in zip(I, cams[:: max(1, len(cams) // 24)])]; s = np.sort(plantas._por_foto(M, I, FOTO)[:, 0])[::-1]
    if float(s[:3].mean()) < (0.45 if bano else 0.70): return 0
    R = recortes(cams, W, H)
    if len(R) < 8: return 0
    Pn = plantas._por_foto(M, [r[2] for r in R], PARCHE); K = list(PARCHE); az, pi = Pn[:, K.index("azulejo")], Pn[:, K.index("pintura")]; Q = {}
    for w in W:
        if _pared(w)[3] < 0.45: continue
        nu, nz, _ = celdas(w, H); E = np.zeros(nu * nz); hay = 0
        for (nm, i, _), a, b in zip(R, az, pi):
            if nm == w["nombre"]: hay += 1; E[i] = 1 if a > 0.5 else -1 if b > 0.5 else 0
        E = E.reshape(nz, nu); Q[w["nombre"]] = (w, E, hay, decidir(E, H))
    si = {n: q for n, q in Q.items() if q[3]}
    t.log("azulejo palmo a palmo: " + ", ".join(f"{n} {int((q[1] > 0).sum())} sí, {int((q[1] < 0).sum())} pintura de {q[2]}" for n, q in Q.items() if q[2]))
    if not si or sum(q[3]["si"] for q in si.values()) < 7:                    # (25 dic) de cerca y sin luz, un azulejo grande y mate parece pintura: se le buscan las juntas
        if not bano or not CFG.get("azulejo_por_juntas", True): return 0
        import azulejo_dibujo
        os.makedirs(t.ruta("texturas"), exist_ok=True); return azulejo_dibujo.poner(t, esc, cams, {}, H)
    z1 = float(np.average([q[3]["z1"] for q in si.values()], weights=[q[3]["si"] for q in si.values()])); z1 = H if z1 > 0.88 else z1 * H
    for n, (w, E, hay, r) in Q.items():                                       # en un baño, la pared que no se ve (o casi) va como las demás
        if r is None and bano and (E < 0).sum() == 0 and len(si) >= 2: si[n] = (w, E, hay, dict(u0=0.0, u1=1.0, z1=z1 / H, si=0, no=0))
    # el tamaño de la pieza: con los trozos enderezados de una sola foto
    P = []; col = []
    for n, (w, E, hay, r) in si.items():
        if not r["si"]: continue
        a, e, nor, L = _pared(w); nu, nz, X = celdas(w, H); vis = []
        for k, c in enumerate(cams):
            if (np.asarray(c.C) - X.mean(0)) @ nor < 0.2: continue
            ok, _, _, _ = g.visibles(c, X); c._prof = None; m = ok & (E.ravel() > 0)
            if m.sum() >= 3: D = X[m] - np.asarray(c.C); d = np.linalg.norm(D, axis=1); vis.append((float((np.clip(np.abs(D @ nor) / d - 0.2, 0, 1) / (0.4 + d)).sum()), k))
        el = []
        for _, k in sorted(vis, reverse=True):
            if all(abs(k - q) > max(3, len(cams) // 45) for q in el): el.append(k)
            if len(el) == 6: break
        for k in el:
            im, cb = g.textura_nitida([cams[k]], np.array([*a, 0.0]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), L, H, normal=nor, px_m=PX, max_cams=1)
            if cb < 0.03: continue
            v = g.ULTIMA_MASCARA.copy(); yy, xx = np.mgrid[0:v.shape[0], 0:v.shape[1]]; ce = E[np.clip(((v.shape[0] - 1 - yy) / v.shape[0] * nz).astype(int), 0, nz - 1), np.clip((xx / v.shape[1] * nu).astype(int), 0, nu - 1)] > 0; m = v & ce
            if m.sum() < 0.05 * PX * PX: continue
            l = im.astype(np.float32).mean(2); lb = ndimage.gaussian_filter(np.where(m, l, 0), 0.02 * PX) / np.maximum(ndimage.gaussian_filter(m.astype(np.float32), 0.02 * PX), 1e-3); m &= lb > 0.6 * np.percentile(lb[m], 75); P.append((im, m)); q = im[m].astype(np.float32); y = q.mean(1); col.append(np.median(q[(y >= np.percentile(y, 40)) & (y <= np.percentile(y, 90))], 0))
    an, al, nota = se_repite(P, PX) if P else (None, None, 0.0); medido = (an, al); an, al = an or al or 0.20, al or an or 0.20
    cs = plantas._notas(M, [r_[2] for r_, a in sorted(zip(R, az), key=lambda q: -q[1])[:24] if a > 0.5] or [R[0][2]], COLOR); k = max(cs, key=cs.get); m = np.median(np.array(col), 0) if col else np.array([225, 224, 220.0])
    if k == "blanco" or k == "crema" and cs["blanco"] > 0.7 * cs[k] or m.min() > 200 and m.max() - m.min() < 22: c = [236, 236, 232]; ju = [192, 188, 180]
    else: c = [int(v) for v in np.clip(m, 25, 240)]; ju = [int(v) for v in np.clip(m * (0.80 if m.mean() > 110 else 1.35), 20, 235)]
    os.makedirs(t.ruta("texturas"), exist_ok=True); Image.fromarray(pieza_lisa(c, ju, an, al)).save(t.ruta("texturas", "alicatado_liso.png"))
    for n, (w, E, hay, r) in si.items():
        L = _pared(w)[3]; w["alicatado"] = dict(img="alicatado_liso.png", ancho=float(an), alto=float(al), pieza=[float(an), float(al)], color=c, junta=ju, clase="azulejo", lisa=True, u0=round(r["u0"] * L, 3), u1=round(r["u1"] * L, 3), z1=round(z1, 3), fu=0.0, fz=0.0, sh=0.0, por_fotos=True)
    t.log(f"azulejo visto en las fotos: {len(si)} paredes, hasta {z1:.2f} m; pieza de {100 * an:.0f} × {100 * al:.0f} cm ({'medida' if all(medido) else 'medida a medias' if any(medido) else 'la corriente: no se le ven bien las juntas'}, {nota:.2f}), {k} ({cs[k]:.2f}) {c}")
    if CFG.get("azulejo_con_dibujo", True):                                   # (25 dic) las juntas, buscadas en todas las paredes a la vez; y si las piezas no son todas iguales (columnas de dos colores, una cenefa, mariposas), la pared pieza a pieza
        try:
            import azulejo_dibujo
            azulejo_dibujo.poner(t, esc, cams, {n: (q[0], q[1]) for n, q in si.items()}, z1)
        except Exception as e_: t.log(f"azulejo con dibujo: {type(e_).__name__} {e_}")
    return sum(1 for w in W if w.get("alicatado"))


SANITARIOS = ("inodoro", "banera", "ducha")


def donde(esc, chica=9.0, cerca=1.0):
    """las paredes de un baño en las que iría el azulejo: todas si es pequeño; si no, las que tienen un sanitario cerca"""
    W = [w for w in esc["paredes"] if _pared(w)[3] >= 0.25 and not any(w.get(k) for k in ("papel", "piedra", "ladrillo", "franja", "alicatado"))]; X = np.array([w["a"] for w in esc["paredes"]], float); y = np.roll(X, -1, 0)
    if abs(float((X[:, 0] * y[:, 1] - y[:, 0] * X[:, 1]).sum())) / 2 <= chica: return W
    S = [np.array([o["caja"]["cx"], o["caja"]["cy"]], float) for o in esc["objetos"] if o["tipo"] in SANITARIOS]; r = []
    for w in W:
        a, e, n, L = _pared(w)
        if any(float(np.hypot(*(s - a - e * np.clip((s - a) @ e, 0, L)))) <= cerca for s in S): r.append(w)
    return r


def corriente(t, esc, cams, fotos=None, medida=None, PX=250):
    """(1 ene) un baño de azulejo al que no se le sacan las juntas salía con la pared lisa, de pintura. En las fotos enteras sí se sabe que es azulejo: se dibuja igual, con el color que ya tiene la pared, la junta flojita y la medida que mejor encaje (o la corriente).
    Va lo último, con los colores ya puestos → nº de paredes"""
    W = esc["paredes"]; H = float(esc["medidas"]["alto"])
    if not any(o["tipo"] in SANITARIOS for o in esc["objetos"]) or any(w.get("alicatado") for w in W) or any((q.get("azulejo") for q in esc.get("encimeras") or [])): return 0
    if fotos is None:
        import plantas, verificador
        C = cams[:: max(1, len(cams) // 24)]; I = [Image.fromarray(np.rot90(np.asarray(Image.open(os.path.join(getattr(c, "dir_crudas", None) or c.dir_fotos, c.nombre)).convert("RGB")), verificador.giro(c)).copy()) for c in C]; fotos = plantas._por_foto(verificador._siglip(), I, FOTO)[:, 0]
    s = float(np.sort(np.asarray(fotos, float))[::-1][:3].mean())
    if s < 0.68: return 0
    D = donde(esc)
    if not D: return 0
    if medida is None:
        import azulejo_dibujo as ad
        PA = {}; ta = g.estorban(esc["objetos"])
        for w in D:
            a, e, n, L = _pared(w)
            if L < 0.45: continue
            im, _ = g.textura_nitida(cams, np.array([*a, 0.0]), np.array([*e, 0.0]), np.array([0, 0, 1.0]), L, H, normal=n, px_m=320, max_cams=10, tapan=ta); m = g.ULTIMA_MASCARA.copy()
            for q in (w.get("ventanas") or []) + (w.get("puertas") or []) + (w.get("cuadros") or []): m[max(0, int((H - q.get("z1", 2.0) - 0.03) * 320)):max(0, int((H - max(0, q.get("z0", 0) - 0.03)) * 320)), max(0, int((q["u0"] - 0.03) * 320)):max(0, int((q["u1"] + 0.03) * 320))] = False
            if m.mean() > 0.02: PA[w["nombre"]] = (im, m)
        R = ad.rejilla(PA, 320, H, None, claro=(3.0, 2.2)) if PA else None; medida = (R["an"], R["al"], 0.0) if R else False      # que vayan a rompejuntas no se sabe con tan poco: en fila, que es lo corriente
    ok = bool(medida) and 0.09 <= medida[0] <= 0.42 and 0.09 <= medida[1] <= 0.42      # con juntas flojas, una pieza muy grande es casi siempre casualidad: pocas rayas que casar
    an, al, sh = medida if ok else (0.20, 0.30, 0.0); os.makedirs(t.ruta("texturas"), exist_ok=True); hechas = {}
    for w in D:
        c = [int(v) for v in (w.get("color_liso") or (226, 224, 218))]; k = tuple(c); lu = sum(c) / 3
        if k not in hechas:
            ju = [int(v) for v in np.clip(np.array(c, float) * (0.84 if lu > 90 else 1.3), 15, 245)]; T = pieza_lisa(c, ju, an, al, semilla=len(hechas)); T = np.concatenate([np.roll(T, T.shape[1] // 2, 1), T], 0) if sh else T; f = f"alicatado_corriente{len(hechas)}.png"; Image.fromarray(T).save(t.ruta("texturas", f)); hechas[k] = (f, ju)
        f, ju = hechas[k]; w["alicatado"] = dict(img=f, ancho=float(an), alto=float(al * (2 if sh else 1)), pieza=[float(an), float(al)], color=c, junta=ju, clase="azulejo", lisa=True, u0=0.0, u1=round(_pared(w)[3], 3), z1=round(H, 3), fu=0.0, fz=0.0, sh=0.0, por_fotos=True, corriente=True, medida=ok)
    t.log(f"baño de azulejo sin juntas a la vista (fotos {s:.2f}): {len(D)} paredes con pieza de {100 * an:.0f} × {100 * al:.0f} cm ({'la que mejor encaja' if ok else 'la corriente'}), con el color de la pared"); return len(D)
