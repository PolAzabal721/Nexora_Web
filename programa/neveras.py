"""(24 dic) La nevera, como es: por dónde se parten sus puertas (una encima de otra o dos hojas) y cómo son y dónde están sus tiradores. Sale de su frente enderezado; lo que no se ve claro
se queda como antes (dos puertas y tiradores de barra)."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG


def raya(im, vis, px, eje=0, desde=0.16, hasta=0.86):
    """la junta entre puertas: una raya fina que cruza todo el frente (oscura, o un escalón de luz) → posición (0 a 1 desde arriba o la izquierda) o None"""
    a = np.asarray(im, np.float32).mean(2); a, v = (a, vis) if eje == 0 else (a.T, vis.T); h, w = a.shape; k = max(1, int(round(0.004 * px))); s = max(2, int(round(0.014 * px))); a = ndimage.gaussian_filter1d(a, 0.5 * k, axis=0)[:, int(.08 * w):int(.92 * w)]; v = v[:, int(.08 * w):int(.92 * w)]
    R = []
    for r in range(int(desde * h), int(hasta * h)):
        if r - s < 0 or r + s >= h: continue
        m = v[r - s:r + s + 1].all(0)
        if m.mean() < 0.5: continue
        up, me, ab = a[r - s:r - s // 2][:, m].mean(0), a[r - k // 2:r + k // 2 + 1][:, m].min(0), a[r + s // 2 + 1:r + s + 1][:, m].mean(0); d = np.minimum(up, ab) - me; R.append((float((d > 3.5).mean()), float(np.median(d)), r))
    R = [q for q in R if q[0] > 0.62 and q[1] > 4]
    if not R: return None
    q = max(R, key=lambda q: q[0] * min(q[1], 30)); return q[2] / h


def tiradores(im, W, H, detectar):
    """→ [dict(u, v, lg, hor)] en metros, desde abajo a la izquierda del frente"""
    T = []
    for _, s, u0, u1, v0, v1 in sorted(detectar(Image.fromarray(im), ("handle. knob.", "door handle. drawer handle.")), key=lambda q: -q[1]):
        an, al = (u1 - u0) * W, (v1 - v0) * H; lg, gr = max(an, al), min(an, al)
        if s < 0.22 or not 0.07 < lg < 1.15 or gr > 0.13 or lg < 1.7 * gr: continue
        q = dict(u=float((u0 + u1) / 2 * W), v=float((v0 + v1) / 2 * H), lg=float(lg), hor=bool(an > al), voto=float(s))
        if not any(abs(q["u"] - t["u"]) < 0.5 * max(q["lg"], t["lg"]) * (q["hor"] or t["hor"]) + 0.05 and abs(q["v"] - t["v"]) < 0.5 * max(q["lg"], t["lg"]) * (not q["hor"] or not t["hor"]) + 0.05 for t in T): T.append(q)
    return T[:4]


def poner(t, objs, cams, detectar):
    for o in objs:
        if o["tipo"] != "electrodomestico" or o.get("estilo", "nevera") != "nevera" or o["caja"]["z1"] - o["caja"]["z0"] < 0.75 or not o.get("frente"): continue
        c = g.cara(o["caja"], o["frente"]); W, H = c[3], c[4]; px = 300; im, cob = g.textura_nitida(cams, *c[:5], normal=c[5], px_m=px, max_cams=4)
        if cob < 0.4: t.log(f"{o.get('nombre')}: la nevera se ve poco de frente ({cob:.0%})"); continue
        v = g.ULTIMA_MASCARA; r = raya(im, v, px); q = raya(im, v, px, 1, 0.35, 0.65) if W > 0.78 else None; T = tiradores(im, W, H, detectar)
        if r is None and any(z["hor"] for z in T):                            # la raya no se ve, pero un tirador tumbado va pegado a la junta
            z = max((z for z in T if z["hor"]), key=lambda z: z["voto"]); r = 1 - min(.85, max(.16, (z["v"] + 0.03) / H))
        if r is None and q is None and not T: continue
        o["nevera"] = dict(junta=None if r is None else round(1 - r, 3), dos_hojas=q is not None, tiradores=[{k: (round(x, 3) if isinstance(x, float) else x) for k, x in z.items()} for z in T])
        t.log(f"{o.get('nombre')}: nevera de {W:.2f} × {H:.2f} m, " + (f"puertas partidas a {(1 - r) * H:.2f} m, " if r is not None else "") + ("dos hojas, " if q is not None else "") + f"{len(T)} tiradores " + ", ".join(("tumbado" if z["hor"] else "de pie") + f" de {100 * z['lg']:.0f} cm" for z in T))


def unir(t, objs, est, minimo=0.8):
    """(25 dic) la nevera combi, vista en dos trozos: el de arriba salía como un horno flotando y el de abajo como un armarito. Si lo de arriba es una nevera (SigLIP) y justo debajo hay un mueble que acaba donde ella empieza, es una sola. est: {id: notas}"""
    fuera = []
    for o in objs:
        b = o["caja"]
        if o["tipo"] != "electrodomestico" or not 0.35 < b["z0"] < 1.4 or not 1.35 < b["z1"] < 2.3 or (est.get(o["id"]) or {}).get("nevera", 0) < minimo: continue
        me = None
        for q in objs:
            c = q["caja"]
            if q is o or q["tipo"] not in ("armario", "mueble_bajo", "electrodomestico") or c["z0"] > 0.15 or abs(c["z1"] - b["z0"]) > 0.2 or max(c["sx"], c["sy"]) > 1.05: continue
            d = math.hypot(c["cx"] - b["cx"], c["cy"] - b["cy"])
            if d < 0.4 and (me is None or d < me[0]): me = (d, q)
        if me is None: continue
        q = me[1]; c = q["caja"]; ay = c["yaw"]; e = np.array([[math.cos(ay), math.sin(ay)], [-math.sin(ay), math.cos(ay)]]); R = []
        for k in range(2):                                                    # en los ejes del de abajo: de lado a lado, lo que tienen en común (el vecino se cuela en uno); si no, todo
            L = []
            for z in (b, c): x = float(e[k] @ [z["cx"], z["cy"]]); s_ = abs(math.cos(z["yaw"] - ay)); L.append((x - (z["sx"] if (s_ > 0.7) == (k == 0) else z["sy"]) / 2, x + (z["sx"] if (s_ > 0.7) == (k == 0) else z["sy"]) / 2))
            i0, i1, u0, u1 = max(L[0][0], L[1][0]), min(L[0][1], L[1][1]), min(L[0][0], L[1][0]), max(L[0][1], L[1][1]); R.append((i0, i1) if i1 - i0 >= 0.52 else (u0, u1))
        m = [sum(r) / 2 for r in R]; p = e.T @ np.array(m); nu = dict(cx=float(p[0]), cy=float(p[1]), sx=float(min(0.95, R[0][1] - R[0][0])), sy=float(min(0.85, R[1][1] - R[1][0])), yaw=ay, z0=0.0, z1=b["z1"]); o["caja"] = nu; o.pop("caja_vista", None); fuera.append(q)
        t.log(f"{o.get('nombre')}: es la parte de arriba de una nevera ({est[o['id']]['nevera']:.2f}); con {q.get('nombre')} debajo, una sola de {nu['sx']:.2f} × {nu['sy']:.2f} × {nu['z1']:.2f} m")
    objs[:] = [o for o in objs if not any(o is q for q in fuera)]; return len(fuera)
