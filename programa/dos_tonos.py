"""(29 dic) Muebles de dos tonos: hojas azules con listones de pino alrededor. Salían enteros del color de las hojas. En la foto de frente se mira, hoja a hoja, si junto a cada lado hay una tira de otro color; si la hay en casi todos y siempre del mismo, es el marco del mueble."""
import cv2
import numpy as np

lab = lambda c: cv2.cvtColor(np.float32(c).reshape(1, -1, 3) / 255, cv2.COLOR_RGB2LAB)[0]


def _tira(P, L0, px, umbral=16):
    """perfil (n×3 en Lab) que va del borde hacia dentro de la hoja; → (dónde acaba la tira, en px, y su color) o None"""
    d = P - L0; cr = np.hypot(d[:, 1], d[:, 2]); otro = (cr > umbral) | ((d[:, 0] > 22) & (cr > 8)); n = len(P)      # más oscura y del mismo tono es una junta o una sombra
    if otro[int(0.8 * n):].any(): return None                                    # tan adentro ya tiene que ser hoja
    i = np.flatnonzero(otro)
    if not len(i): return None
    b = i[-1] + 1; a = b
    while a > 0 and (otro[a - 1] or (a > 2 and otro[max(0, a - 1 - max(1, int(0.012 * px))):a - 1].any())): a -= 1      # la rendija entre el montante y la hoja no lo parte
    return (b, np.median(P[a:b][otro[a:b]], 0)) if b - a >= 0.010 * px else None


def medir(img, P, an, al, fuera=0.03, dentro=0.10, flojo=False):
    """img: el frente en RGB (fila 0 = arriba); P: sus hojas → dict(color, listones=[[izq, der, abajo, arriba] en m, por hoja], pomo) o None"""
    H, W = img.shape[:2]; pm, pn = W / an, H / al; M = []; ho = [k for k, p in enumerate(P) if p["tipo"] in ("puerta", "cajon") and not p.get("cuarteron") and not p.get("cristal")]
    if not ho: return None
    I = cv2.cvtColor(np.float32(cv2.GaussianBlur(img[:, :, :3], (0, 0), max(0.6, 0.002 * pm))) / 255, cv2.COLOR_RGB2LAB); va = img[:, :, :3].max(2) > 6
    for k in ho:
        p = P[k]; x0, x1, y0, y1 = p["u0"] * W, p["u1"] * W, (1 - p["v1"]) * H, (1 - p["v0"]) * H; w, h = x1 - x0, y1 - y0
        if w < 0.12 * pm or h < 0.09 * pn: continue
        c = I[int(y0 + .3 * h):int(y0 + .7 * h), int(x0 + .3 * w):int(x0 + .7 * w)]; vc = va[int(y0 + .3 * h):int(y0 + .7 * h), int(x0 + .3 * w):int(x0 + .7 * w)]
        if vc.mean() < 0.6: continue
        L0 = np.median(c[vc], 0); r = []
        for lado in range(4):
            q = pm if lado < 2 else pn; de = min(dentro, 0.42 * (w if lado < 2 else h) / q); a, b = int(round(-fuera * q)), int(round(de * q)); T = []
            for s in range(a, b):
                if lado < 2: x = int(round(x0 + s if lado == 0 else x1 - 1 - s)); T.append(I[int(y0 + .2 * h):int(y0 + .8 * h), x] if 0 <= x < W else None)
                else: y = int(round(y1 - 1 - s if lado == 2 else y0 + s)); T.append(I[y, int(x0 + .2 * w):int(x0 + .8 * w)] if 0 <= y < H else None)
            T = [np.median(t, 0) for t in T if t is not None]; fu = b - a - len(T); z = _tira(np.array(T), L0, q, 10 if flojo else 16) if len(T) > 4 else None
            r.append((max(0.0, (z[0] + fu + a) / q), z[1]) if z else None)
        M.append((k, r, L0))
    if not M: return None
    S = [z for _, r, _ in M for z in r if z]; n = 4 * len(M)
    S = [z for _, r, _ in M for z in r if z and z[0] > 0.004] if len(S) < max(4, 0.55 * n) else S      # las que se quedan en el borde son de lo de al lado
    if len(S) < 2: return None
    C = np.array([s[1] for s in S]); m = np.median(C, 0); ig = np.hypot(C[:, 1] - m[1], C[:, 2] - m[2]) < 14; claro = False
    if len(S) < max(4, 0.55 * n) or ig.sum() < max(4, 0.5 * n) or not any(r[0] and r[1] for _, r, _ in M):
        # (30 dic) con una hoja cortada unos centímetros fuera de su sitio ya no salían los lados: bastan menos si el contraste es muy fuerte, todas las tiras son del mismo color y entran en la hoja (lo de al lado no entra)
        F = [(k, l, z, float(np.hypot(*(z[1] - L0)[1:]))) for k, r, L0 in M for l, z in enumerate(r) if z and np.hypot(*(z[1] - m)[1:]) < 14]; fu = [q for q in F if q[3] > (10 if flojo else 26) and q[2][0] > 0.007]
        ho_ = {q[0] for q in fu}; dos = len(M) == 1 and (P[M[0][0]]["u1"] - P[M[0][0]]["u0"]) * (P[M[0][0]]["v1"] - P[M[0][0]]["v0"]) * an * al > 0.25 and {0, 1} <= {q[1] for q in F} and min(q[3] for q in F if q[1] < 2) > 18 and min(q[2][0] for q in F if q[1] < 2) > 0.012
        if not (len(fu) >= max(3, 0.28 * n) and len(fu) >= 0.75 * len(S) and len(ho_) >= 2 or dos and not flojo): return None
        claro = True
    m = np.median(C[ig], 0); L = [None] * len(P); md = float(np.clip(np.median([s[0] for s, i in zip(S, ig) if i]), 0.008, 0.08))
    for k, r, _ in M: L[k] = [round(float(np.clip(z[0], 0.006, 0.09)), 3) if z and np.hypot(*(z[1] - m)[1:]) < 14 else md if claro else 0.006 for z in r]
    for k in ho:
        if L[k] is None: L[k] = [md] * 4
    po = 0; nt = 0
    for k, r, L0 in M:                                                          # el pomo, ¿del color de los listones?
        p = P[k]
        for t_ in p.get("tiradores") or []:
            x, y = (p["u0"] + t_[0] * (p["u1"] - p["u0"])) * W, (1 - p["v0"] - t_[1] * (p["v1"] - p["v0"])) * H; rr = max(2, int(0.025 * pm)); q = I[max(0, int(y) - rr):int(y) + rr + 1, max(0, int(x) - rr):int(x) + rr + 1].reshape(-1, 3); nt += 1; po += bool(len(q) and t_[3] < 0.09 and np.mean(np.hypot(q[:, 1] - m[1], q[:, 2] - m[2]) < 14) > 0.12)
    rgb = cv2.cvtColor(np.float32(m).reshape(1, 1, 3), cv2.COLOR_LAB2RGB)[0, 0]; return dict(color=[int(round(float(np.clip(v, 0, 1)) * 255)) for v in rgb], listones=L, pomo=bool(nt and po >= 0.5 * nt), lados=f"{int(ig.sum())} de {n}")


def del_juego(objs, log=print):
    """(30 dic) la cómoda del mismo juego, vista borrosa: sus tiras se adivinan, pero no bastan solas. Si otro mueble de la casa tiene las hojas del mismo color y sus listones, estos son los mismos"""
    J = [o for o in objs if o.get("dos_tonos")]; n = 0
    for o in objs:
        f = o.pop("_tono_flojo", None)
        if not f or o.get("dos_tonos"): continue
        h = lab(o.get("color_frente") or o["color"])[0]
        for q in J:
            hq, lq, lf = lab(q.get("color_frente") or q["color"])[0], lab(q["dos_tonos"]["color"])[0], lab(f["color"])[0]; a, b = (lq - hq)[1:], (lf - h)[1:]
            if np.linalg.norm((h - hq) * [0.4, 1, 1]) > 15 or np.dot(a, b) < 0.8 * np.linalg.norm(a) * np.linalg.norm(b): continue
            o["dos_tonos"] = dict(q["dos_tonos"]); n += 1; log(f"  {o.get('nombre')}: del mismo juego que {q.get('nombre')}, con sus listones {q['dos_tonos']['color']}")
            for p, l in zip(o["paneles"], f["listones"]):
                if l: p["listones"] = l
            break
    return n


def cuerpos(objs):
    """los costados y la tapa van del color de los listones, salvo los que se midieron de otro distinto del de las hojas (y los de cocina, que son del color de las hojas)"""
    for o in objs:
        d = o.get("dos_tonos")
        if not d or o.get("bajo_encimera") or o.get("de_cocina") or o["caja"]["z0"] > 0.9: continue
        h = lab(o.get("color_frente") or o["color"])[0]; o["color_lados"] = d["color"]; ct = o.get("color_tapa")
        if not ct or np.linalg.norm(lab(ct)[0] - h) < 18: o["color_tapa"] = d["color"]
