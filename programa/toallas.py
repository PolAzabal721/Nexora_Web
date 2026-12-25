"""(25 dic) Las toallas y los paños colgados. En 23 casas se ven trece de verdad (en el radiador del baño, en la barra del horno, en el borde de la bañera, de un gancho) y no salía ninguna.
Las señala el segundo detector (menudo.py), que también llama toalla a unos papeles clavados, a una muestra de pintura o a un muñeco: lo que son lo dice SigLIP. Solo se cuelgan de algo que esté en el dibujo y pueda sostenerlas."""
import math, os
import numpy as np
from PIL import Image
import menudo
import verificador as ve

QUE = {"colgada": ["a towel hanging on a heated towel rail", "a towel hanging over a radiator", "a tea towel hanging in a kitchen", "a towel draped over the edge of a bathtub", "an oven glove hanging on an oven door handle"], "gancho": ["a towel hanging from a hook on a wall"],
       "suelo": ["a towel lying on the floor", "a bath mat on the floor"], "doblada": ["folded towels stacked on a bed", "folded towels on a shelf"], "cesto": ["dirty clothes in a laundry basket", "a pile of clothes"],
       "nada": ["sheets of paper pinned on a notice board", "a patch of paint on a wall", "wooden cutting boards leaning on a wall", "a soft toy", "a christmas stocking", "a blanket over a chair", "a jacket on a chair", "a cushion", "a curtain", "a door", "a sheepskin rug", "a shower curtain"]}


def _local(o, X): b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); x, y = X[0] - b["cx"], X[1] - b["cy"]; return x * c + y * s, -x * s + y * c


def _color(cams, G, n=5):
    """el que más se repite en el centro de su recuadro, en las fotos que la ven más grande"""
    from cosas import color_de
    C = []
    for q in sorted([q for q in G["L"] if not q["corte"]], key=lambda q: -q["an"] * q["al"])[:n]:
        c = cams[q["foto"]]; im = np.rot90(np.asarray(Image.open(os.path.join(c.dir_fotos, c.nombre)).convert("RGB")), ve.giro(c)); C.append(np.array(color_de(im, q["a"]), float) * np.array(getattr(c, "gan", np.ones(3)), float))
    return [int(v) for v in np.clip(np.median(C, 0), 0, 250)] if C else [205, 200, 192]


def colgadero(objs, G):
    """de qué cuelga → (mueble, su sitio en él: {x, y, z, hacia, r}) o None. El sitio es el de la barra; hacia: adónde mira la cara de delante"""
    X = G["X"]; arriba = float(X[2] + G["al"] / 2); me = None
    for o in objs:
        if o["tipo"] not in ("radiador", "electrodomestico", "banera") or o.get("campana"): continue
        b = o["caja"]; ex, ey = b["sx"] / 2, b["sy"] / 2; x, y = _local(o, X); fu = math.hypot(max(0.0, abs(x) - ex), max(0.0, abs(y) - ey))
        if o["tipo"] == "radiador":
            if fu > 0.24 or not b["z0"] < X[2] < b["z1"] + 0.10: continue
            largo = ex >= ey; d = o.get("detras_corto", o.get("detras", 1)); fondo = d * min(ex, ey); lim = max(ex, ey) - 0.5 * min(G["an"], 1.8 * max(ex, ey)) - 0.03; u = float(np.clip(x if largo else y, -max(0.0, lim), max(0.0, lim)))
            if o.get("clase") == "toallero": p, r, z = 0.082, 0.014, float(np.clip(arriba, b["z0"] + 0.2, b["z1"] - 0.02))
            else: p, r, z = 0.068, 0.040, b["z1"] - 0.030      # por encima del radiador entero
            v = fondo - d * p; q = dict(x=u if largo else v, y=v if largo else u, z=z, hacia=[0, -d] if largo else [-d, 0], r=r)
        elif o["tipo"] == "electrodomestico":
            if o.get("estilo") not in ("horno", "cocina") or fu > 0.16 or not 0.2 < X[2] < b["z1"] - 0.05: continue
            fr = o.get("frente", "y0"); s = -1 if fr[1] == "0" else 1; eje = fr[0]; W, F = (ex, ey) if eje == "y" else (ey, ex); u = float(np.clip(x if eje == "y" else y, -0.75 * W + G["an"] / 2, 0.75 * W - G["an"] / 2)) if 1.5 * W > G["an"] else 0.0
            if (y if eje == "y" else x) * s < 0: continue
            v = s * (F + 0.035); q = dict(x=u if eje == "y" else v, y=v if eje == "y" else u, z=b["z1"] - 0.17, hacia=[0, s] if eje == "y" else [s, 0], r=0.012)
        else:
            if fu > 0.16 or X[2] > b["z1"] + 0.12 or o.get("estilo") == "ducha": continue
            fr = o.get("frente") or ("y0" if ex >= ey else "x0"); s = -1 if fr[1] == "0" else 1; eje = fr[0]; W, F = (ex, ey) if eje == "y" else (ey, ex); u = float(np.clip(x if eje == "y" else y, -W + 0.12 + G["an"] / 2, W - 0.12 - G["an"] / 2)) if 2 * W > G["an"] + 0.3 else 0.0; v = s * (F - 0.022)
            q = dict(x=u if eje == "y" else v, y=v if eje == "y" else u, z=max(0.45, min(b["z1"], 0.62)), hacia=[0, s] if eje == "y" else [s, 0], r=0.034)
        if me is None or fu < me[2]: me = (o, q, fu)
    return me and me[:2]


def poner(t, esc, cams, D=None, notas=None, tope=8):
    """→ cuántas ha colgado: en o["toallas"] las de los muebles y en los detalles de la pared las de un gancho"""
    import paredes_vistas as pv
    D = menudo.mirar(t, cams) if D is None else D; n = 0; dicho = []
    for G in sorted(menudo.agrupar(cams, D, clases={"towel"}), key=lambda G: -G["veces"] * G["voto"]):
        if G["veces"] < 3 or G["voto"] < 0.5 or n >= tope or not (0.08 < G["an"] < 1.1 and 0.06 < G["al"] < 1.4) or G["X"][2] < 0.15: continue
        r = colgadero(esc["objetos"], G); w = None if r else pv._pared_de(esc, G["X"], 0.16)
        if r is None and (w is None or not 0.5 < G["X"][2] < 1.9): continue
        if notas is None:
            import plantas
            F = pv._recortes(cams, G)
            if not F: continue
            p = plantas._notas(ve._siglip(), F, QUE)
        else: p = notas(G)
        k = max(p, key=p.get)
        if k not in ("colgada", "gancho") or p["colgada"] + p["gancho"] < 0.6 or (r is None and p["gancho"] < 0.35): continue
        an, al = float(np.clip(G["an"], 0.12, 0.75)), float(np.clip(G["al"], 0.14, 0.95)); col = _color(cams, G) if notas is None else [200, 196, 190]
        if r:
            o, q = r; ya = o.setdefault("toallas", []); eje = "y" if q["hacia"][1] == 0 else "x"
            if any(abs(z[eje] - q[eje]) < 0.45 * (z["an"] + an) and abs(z["z"] - q["z"]) < 0.10 for z in ya): continue
            al = min(al, q["z"] - o["caja"]["z0"] - 0.03 if o["tipo"] != "electrodomestico" else 0.42); ya.append(dict(q, an=round(an, 3), al=round(max(0.12, al), 3), al2=round(max(0.10, al * 0.8), 3), color=col)); donde = o.get("nombre") or o["tipo"]
        else:
            w, d, u = w; L = w.setdefault("detalles", [])
            if any(z["que"] == "toalla" and abs(z["u"] - u) < 0.2 for z in L): continue
            L.append(dict(que="toalla", u=round(float(u), 3), z=round(float(G["X"][2] + al / 2), 3), an=round(min(an, 0.42), 3), al=round(al, 3), color=col, visto=int(G["veces"]))); donde = w["nombre"]
        n += 1; dicho.append(f"{an:.2f} × {al:.2f} m en {donde} {col} ({G['veces']} fotos, {p['colgada'] + p['gancho']:.2f})")
    if n: t.log("toallas colgadas: " + "; ".join(dicho))
    return n
