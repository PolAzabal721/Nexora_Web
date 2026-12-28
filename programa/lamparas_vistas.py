"""(25 dic) Las lámparas de pie y las de mesa, seguidas de foto en foto con el segundo detector (menudo.py). Se buscaban en veinticuatro fotos sueltas (cinco minutos por casa) y se perdía una de cada tres, y otras se inventaban: una pantalla flotando en un baño.
Cada una sale con su sitio y su alto a dos o tres centímetros; si lo que tiene debajo es un mueble, va encima; si no, de pie en el suelo. Las que ya había y no se ven en ninguna foto, fuera."""
import math, os
import numpy as np
from PIL import Image
import verificador as ve


def juntar(L):
    """la misma lámpara entera en unas fotos y medio tapada en otras: mismo sitio y misma altura por arriba → la que se ve más entera"""
    out = []
    for q in sorted(L, key=lambda q: (-(q["zt"] - q["zb"]) * min(1.0, q["veces"] / 5))):
        r = next((r for r in out if math.hypot(r["x"] - q["x"], r["y"] - q["y"]) < 0.42 and (abs(r["zt"] - q["zt"]) < 0.17 or q["zb"] > r["zb"] - 0.05 and q["zt"] < r["zt"] + 0.05)), None)
        if r is None: out.append(q)
        else: r["veces"] += q["veces"]; r["voto"] = max(r["voto"], q["voto"])
    return out


def sitio(q, S, H, objs, local):
    """dónde se apoya → (x, y, z0, de, tapada) o None si es del techo o de la pared"""
    if q["zt"] > H - 0.30 or q["zb"] > H - 0.75 or q["zb"] > 1.50 and q["zt"] - q["zb"] < 0.60: return None      # del techo, o la araña de la habitación de al lado
    me = None
    for s in S[:-1]:                                                          # justo encima de un mueble (que en el plano puede estar un palmo más acá)
        lu, lv = (float(v) for v in local(s, (q["x"], q["y"]))); f = math.hypot(max(0.0, abs(lu) - s["sx"] / 2), max(0.0, abs(lv) - s["sy"] / 2)); dz = q["zb"] - s["z"]
        if f > (0.60 if abs(dz) < 0.08 and q["zb"] > 0.4 else 0.32) or not -0.15 < dz < 0.17: continue
        if me is None or abs(dz) + 0.5 * f < me[0]: me = (abs(dz) + 0.5 * f, s, lu, lv)
    if me is None and q["zb"] > 0.30:                                         # no se le ve la base: si está encima de un mueble más bajo, ahí
        for s in S[:-1]:
            lu, lv = (float(v) for v in local(s, (q["x"], q["y"]))); dz = q["zb"] - s["z"]
            if abs(lu) < s["sx"] / 2 + 0.05 and abs(lv) < s["sy"] / 2 + 0.05 and 0.17 <= dz < 0.50 and s["z"] > 0.3 and (me is None or dz < me[0]): me = (dz, s, lu, lv)
    if me:
        _, s, lu, lv = me; r = 0.09; lu, lv = float(np.clip(lu, -max(0.0, s["sx"] / 2 - r), max(0.0, s["sx"] / 2 - r))), float(np.clip(lv, -max(0.0, s["sy"] / 2 - r), max(0.0, s["sy"] / 2 - r))); c, k = math.cos(s["yaw"]), math.sin(s["yaw"]); return s["cx"] + c * lu - k * lv, s["cy"] + k * lu + c * lv, float(s["z"]), s["de"], False
    if q["zt"] > 1.05 and (q["zb"] < 0.30 or q["zt"] - q["zb"] > 0.20): return q["x"], q["y"], 0.0, "suelo", q["zb"] > 0.30
    return None


def poner(t, esc, cams):
    import menudo, cosas
    objs, H = esc["objetos"], float(esc["medidas"]["alto"]); D = menudo.mirar(t, cams); S = cosas.apoyos(esc); L = []; B = esc["medidas"]["caja"]
    for G in menudo.agrupar(cams, D, clases={"lamp"}):
        if G["veces"] < 3 and not (G["veces"] >= 2 and G["voto"] > 0.80) or G["voto"] < 0.42 or G["veces"] / max(G["veces"], G["vistas"], 1) < 0.15: continue
        al, _ = menudo.alto_y_fondo(G, 1.0); X = G["X"]
        if not (0.08 < G["an"] < 1.3 and 0.16 < al < 2.3) or not (B["x0"] - 0.1 < X[0] < B["x1"] + 0.1 and B["y0"] - 0.1 < X[1] < B["y1"] + 0.1): continue
        L.append(dict(x=float(X[0]), y=float(X[1]), zb=float(X[2] - al / 2), zt=float(X[2] + al / 2), an=float(G["an"]), veces=int(G["veces"]), voto=float(G["voto"]), G=G))
    n = [0, 0, 0]; vistas = []; dicho = []
    for q in juntar(L):
        r = sitio(q, S, H, objs, cosas.local)
        if r is None: continue
        x, y, z0, de, tapada = r
        if z0 == 0.0 and q["zt"] < 0.9: continue                              # un farol en el suelo no es una lámpara de pie
        b = max(q["G"]["L"], key=lambda z: z["valor"] * (0.3 if z["corte"] else 1.0)); c = cams[b["foto"]]; k = ve.giro(c); im = np.rot90(c.imagen(), k); a = b["a"]; m = 0.06 * max(b["an"], b["al"]); f = np.ascontiguousarray(im[max(0, int(a[1] - m)):int(a[3] + m) + 1, max(0, int(a[0] - m)):int(a[2] + m) + 1]); ga = np.array(getattr(c, "gan", np.ones(3)), float); f = np.clip(f * ga, 0, 255).astype(np.uint8); c.libre(); h_, w_ = f.shape[:2]; p = f[int(.08 * h_):int(.30 * h_) + 1, int(.3 * w_):int(.7 * w_) + 1].reshape(-1, 3); an = float(np.clip(q["an"], 0.12, 0.62 if q["an"] < 0.7 else 0.9))
        o = min((o for o in objs if o["tipo"] == "lampara_pie" and math.hypot(o["caja"]["cx"] - x, o["caja"]["cy"] - y) < 0.55 and abs(o["caja"]["z1"] - q["zt"]) < 0.45), key=lambda o: math.hypot(o["caja"]["cx"] - x, o["caja"]["cy"] - y), default=None); nueva = o is None or id(o) in vistas
        if nueva: o = dict(id=max([z["id"] for z in objs] + [0]) + 1, tipo="lampara_pie", nombre="lámpara de mesa" if z0 > 0.3 else "lámpara de pie", puntos=0, desde_fotos=True, texturas={}, color=[int(v) for v in np.median(p, 0)] if len(p) else [226, 220, 208]); objs.append(o)
        o.update(confianza=round(q["voto"], 2), detecciones=q["veces"], base=round(z0, 3), base_tapada=bool(tapada), caja=dict(cx=float(x), cy=float(y), sx=min(0.6, an), sy=min(0.6, an), yaw=0.0, z0=float(z0), z1=float(min(H - 0.05, max(q["zt"], z0 + 0.18))))); o["vista_dfine"] = True; vistas.append(id(o)); n[0 if nueva else 1] += 1
        os.makedirs(t.ruta("recortes"), exist_ok=True); Image.fromarray(f).save(t.ruta("recortes", "obj%02d.jpg" % o["id"]), quality=93); dicho.append(f"{'nueva' if nueva else 'ya estaba'}, {100 * an:.0f} cm, de {z0:.2f} a {o['caja']['z1']:.2f} m, {'en el suelo' if z0 == 0 else 'encima de ' + str(next((z.get('nombre') for z in objs if z['id'] == de), de))} ({q['veces']} fotos, {q['voto']:.2f})")
    for o in [o for o in objs if o["tipo"] == "lampara_pie" and id(o) not in vistas]:      # la que solo dice el otro detector: si está a la vista en seis fotos y este no la ve en ninguna, no está
        V, m = menudo.que_ve(cams, D, o["caja"], minimo=0.20); d = min((math.hypot(q["x"] - o["caja"]["cx"], q["y"] - o["caja"]["cy"]) for q in L), default=9)
        if m >= 6 and V.get("lamp", 0.0) / m < 0.06 and d > 0.5: objs.remove(o); n[2] += 1; dicho.append(f"fuera la de ({o['caja']['cx']:.2f}, {o['caja']['cy']:.2f}): a la vista en {m} fotos y en ninguna es una lámpara (parece {max(V, key=V.get) if V else 'nada'})")
    t.log(f"lámparas seguidas foto a foto: {n[0]} nuevas, {n[1]} que ya estaban, {n[2]} fuera" + (": " + "; ".join(dicho) if dicho else "")); return n


def bajo_mueble(t, esc, cams, fuera):
    """(26 dic) lo que parecía una lamparita encima de la encimera era el foco de debajo del armario: se pone donde está, pegado al fondo del armario, y del tono con que ilumina (casi blanco, amarillo o azulado). fuera: las lámparas quitadas, con lo que parecen → cuántos"""
    import comprobar
    L = esc.setdefault("luces_mueble", [])
    for o in fuera:
        if o.get("parece") not in comprobar.BAJO_MUEBLE: continue
        b = o["caja"]; me = None
        for q in esc["objetos"]:
            a = q["caja"]
            if q["tipo"] not in ("armario", "mueble_bajo", "estanteria") or not 1.15 < a["z0"] < 1.80 or not b["z0"] - 0.1 < a["z0"] < b["z1"] + 0.35: continue
            c, s = math.cos(a["yaw"]), math.sin(a["yaw"]); d = np.array([b["cx"] - a["cx"], b["cy"] - a["cy"]]); x, y = d @ [c, s], d @ [-s, c]; ex, ey = max(0.02, a["sx"] / 2 - 0.06), max(0.02, a["sy"] / 2 - 0.06); x_, y_ = float(np.clip(x, -ex, ex)), float(np.clip(y, -ey, ey)); r = math.hypot(x - x_, y - y_)
            if r < 0.40 and (me is None or r < me[0]): me = (r, q["id"], a["cx"] + c * x_ - s * y_, a["cy"] + s * x_ + c * y_, a["z0"])
        if me is None or any(math.hypot(z["x"] - me[2], z["y"] - me[3]) < 0.25 for z in L): continue
        T = []
        for im in comprobar.fotos(cams, dict(b), 0.10, 4):                    # el tono, en lo más claro que no está quemado
            p = np.asarray(im, float).reshape(-1, 3); p = p[p.max(1) < 252]; l = p.sum(1)
            if len(p) < 50: continue
            k = l >= np.percentile(l, 96); T.append(np.median(p[k], 0) / max(1.0, np.median(p[k])))
        c = np.median(T, 0) if T else np.array([1.0, 0.95, 0.88]); c = np.clip(c / c.max(), 0.55, 1.0); L.append(dict(x=round(float(me[2]), 3), y=round(float(me[3]), 3), z=round(float(me[4]), 3), mueble=me[1], color=[round(float(v), 3) for v in c])); t.log(f"foco debajo del mueble {me[1]}: a {me[4]:.2f} m, tono {np.round(c, 2).tolist()}")
    return len(L)


LUZ = {"si": ["a lamp casting a warm glow on the wall behind it", "a glowing lamp"], "no": ["a lamp in daylight, not lit", "an unlit lamp"], "otro": ["a plain ceiling", "a plain wall", "a picture frame"]}      # en 33 lámparas de 9 casas (9 encendidas): las apagadas, de 0,49 para abajo; siete de las nueve encendidas, de 0,58 para arriba


def encendida(F, notas):
    """F: recortes de una lámpara, tal cual los hizo el móvil → (probabilidad de que esté encendida, en su mejor mitad de fotos; qué parte de su centro sale quemada)"""
    q = []
    for f in F:
        a = np.asarray(f.convert("RGB")).astype(np.float32); h, w = a.shape[:2]; c = a[int(0.22 * h):int(0.78 * h), int(0.22 * w):int(0.78 * w)]; q.append(float((c.min(2) > 236).mean()))
    p = np.sort(np.asarray(notas(F, LUZ), float)[:, 0])[::-1]; return float(p[:max(1, (len(p) + 1) // 2)].mean()), float(np.median(q))


def encender(t, objs, cams, notas=None, fotos=None):
    """(26 dic) todas las lámparas se dibujaban encendidas, también las de una casa grabada de día: pantallas que brillan donde no brillan, y una mancha blanca de bombilla en la mesa barnizada. → o["encendida"] en las que se ven → cuántas están apagadas"""
    n = 0; L = [o for o in objs if o["tipo"] in ("lampara_techo", "lampara_pie")]
    if not L: return 0
    if notas is None:
        import plantas, verificador
        M = verificador._siglip(); notas = lambda F, D: plantas._por_foto(M, F, D)
    if fotos is None:
        import comprobar
        fotos = lambda o: comprobar.fotos(cams, o["caja"], 0.12, 4)
    dice = []
    for o in L:
        F = fotos(o)
        if not F: continue
        p, q = encendida(F, notas); s = p + 1.2 * min(0.35, q); o["encendida"] = bool(s > 0.505); n += not o["encendida"]; dice.append(f"{o.get('nombre')} {'encendida' if o['encendida'] else 'apagada'} ({p:.2f}, quemado {q:.0%})")
    if dice: t.log("lámparas: " + "; ".join(dice))
    return n
