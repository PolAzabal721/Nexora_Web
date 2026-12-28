"""(25 dic) Estores y persianas. En una de cada tres casas hay uno en alguna ventana y no se dibujaba ninguno: salía la ventana pelada o, peor, unas cortinas hasta el suelo que no existen (el detector llama «cortina» a un estor).
Se busca en la ventana enderezada, con las fotos tal cual: dónde está cada uno (de lado a lado y hasta dónde baja), de qué clase es, su color de verdad (delante de una ventana la tela sale oscura: se corrige con la pared de al lado,
que tiene la misma luz) y, en las persianas, cada cuánto va una lama. Los modelos, en modelos_estores.py."""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
import geometria as g
from comun import CFG

QUE = {"romano": ["a roman blind over a window", "a fabric roman shade with horizontal folds"], "enrollable": ["a roller blind on a window", "a flat roller shade pulled down over a window"], "veneciana": ["venetian blinds on a window", "horizontal slat blinds"],
       "vertical": ["vertical blinds with wide fabric slats"], "contraventana": ["white plantation shutters on a window"], "cortina": ["a curtain hanging next to a window", "a sheer curtain on a window"],
       "nada": ["a window without any blind or curtain", "a view through a window", "a glass door", "a plain wall", "a piece of furniture", "a kitchen cabinet"]}
CLASES = ("romano", "enrollable", "veneciana", "vertical", "contraventana")
TEXTOS = ("window blind. roman shade. roller blind. venetian blinds.", "curtain. window blind.")
PX = 300


def candidatos(D, an, al, v, u0, z0, z1):
    """los recuadros que pueden ser un estor de esta ventana, en metros de la pared. D: lo que dice el detector en la ventana enderezada (an × al metros, desde u0 y z0) → [dict(u0, u1, z0, z1, voto)] sin repetir.
    Un estor cuelga de lo alto de la ventana: lo que empieza a media ventana es lo que se ve por ella; una tira por encima, la pared"""
    C = []
    for et, s, a, b, c, d in D:
        if not any(x in et for x in ("blind", "shade", "curtain")): continue
        q = dict(u0=u0 + a * an, u1=u0 + b * an, z0=z0 + c * al, z1=z0 + d * al, voto=float(s), et=et); W = q["u1"] - q["u0"]; den = max(0.0, min(q["u1"], v["u1"]) - max(q["u0"], v["u0"]))
        if W < 0.25 or q["z1"] - q["z0"] < 0.08 or den < 0.6 * W or W < 0.25 * (v["u1"] - v["u0"]) or q["z1"] < v["z1"] - max(0.25, 0.2 * (v["z1"] - v["z0"])) or q["z0"] > v["z1"] - 0.03: continue
        q["cortina"] = q["voto"] if "curtain" in et and "blind" not in et and "shade" not in et else 0.0; q["estor"] = 0.0 if q["cortina"] else q["voto"]; C.append(q)
    out = []
    for q in sorted(C, key=lambda q: -q["voto"]):
        A = (q["u1"] - q["u0"]) * (q["z1"] - q["z0"]); rep = None
        for z in out:
            i = max(0.0, min(q["u1"], z["u1"]) - max(q["u0"], z["u0"])) * max(0.0, min(q["z1"], z["z1"]) - max(q["z0"], z["z0"])); Az = (z["u1"] - z["u0"]) * (z["z1"] - z["z0"])
            if i > 0.5 * min(A, Az): rep = z; break
        if rep is None: out.append(dict(q, veces=1))
        elif abs(q["z0"] - rep["z0"]) < 0.08 and abs(q["u0"] - rep["u0"]) < 0.08 and abs(q["u1"] - rep["u1"]) < 0.08: rep["veces"] += 1; rep["cortina"] = max(rep["cortina"], q["cortina"]); rep["estor"] = max(rep["estor"], q["estor"])
    return [q for q in out if not (q["cortina"] > 1.2 * q["estor"] and q["z1"] - q["z0"] > 1.6 * (q["u1"] - q["u0"]))]      # más alta que ancha y con más votos de cortina: es una cortina


def paso_de_lamas(im, px):
    """cada cuántos metros va una lama: el ritmo que se repite de arriba abajo por toda la persiana → (paso, cuánto destaca) o None. Entre 16 mm y 70 mm"""
    G = np.asarray(im, np.float32).mean(2); h, w = G.shape
    if h < 0.25 * px or w < 0.2 * px: return None
    G = G - ndimage.gaussian_filter1d(G, 0.045 * px, axis=0); T = [G[:, i:i + max(4, w // 12)].mean(1) for i in range(0, w - w // 12, max(4, w // 12))]; n = 4096; S = np.mean([np.abs(np.fft.rfft((t - t.mean()) * np.hanning(h), n)) / (t.std() + 1.0) for t in T], 0); f = np.fft.rfftfreq(n, 1.0 / px); m = (f > 1 / 0.070) & (f < 1 / 0.016)
    if not m.any(): return None
    k = np.flatnonzero(m)[int(S[m].argmax())]; r = float(S[k] / np.median(S[m])); return (float(1 / f[k]), r) if r > 3.0 else None


def color(im, q, u0, z1, px, v, pared=None, clase="enrollable"):
    """im: la ventana enderezada (de u0 a la derecha y de z1 hacia abajo) → el color de la tela con la luz de la habitación. pared: el color ya medido de esa pared; el mismo trozo de pared, al lado de la ventana, dice cuánto oscurece ahí"""
    h, w = im.shape[:2]; fi = lambda z: int(np.clip((z1 - z) * px, 0, h)); co = lambda u: int(np.clip((u - u0) * px, 0, w)); a = im[fi(q["z1"] - 0.02):fi(q["z0"] + 0.02), co(q["u0"] + 0.03):co(q["u1"] - 0.03)].reshape(-1, 3).astype(float)
    if len(a) < 50: return [226, 224, 218]
    if clase in ("veneciana", "contraventana", "vertical"):                   # entre lama y lama se ve la calle: manda lo que más se repite de lo que no es calle
        s = a.max(1) - a.min(1); lu = a.mean(1); m = (lu > np.percentile(lu, 35)) & (lu < np.percentile(lu, 90)); c = np.median(a[m], 0) if m.sum() > 30 else np.median(a, 0)
        if clase != "vertical" and np.median(s[m] if m.sum() > 30 else s) < 0.30 * max(1.0, c.max()) and c.mean() > 85: return [236, 235, 230]      # clara y sin color: blanca (a contraluz sale gris)
    else: c = np.median(a, 0)
    k = 1.0
    if pared is not None:
        M = np.zeros((h, w), bool); M[:, :co(v["u0"] - 0.05)] = True; M[:, co(v["u1"] + 0.05):] = True; M[:fi(max(v["z1"], q["z1"]) + 0.04)] = True; al = im[M].astype(float)
        if len(al) > 0.02 * h * w:
            p = np.asarray(pared, float); d = np.abs(al / np.maximum(1, al.mean(1, keepdims=True)) - p / p.mean()).max(1); al = al[(d < 0.16) & (al.mean(1) > 25)]      # solo lo que es de la pared (del mismo tono), no un mueble
            if len(al) > 0.01 * h * w: k = float(np.clip(p.mean() / np.median(al.mean(1)), 0.85, 1.7))
    return [int(x) for x in np.clip(c * k, 0, 246)]


def hasta_donde(im, q, u0, z1, px):
    """hasta dónde baja la tela: a veces el recuadro coge también el cristal de debajo. Lo de arriba es tela; se baja mientras las filas sigan siendo de su color → z del borde"""
    h, w = im.shape[:2]; a = im[int(np.clip((z1 - q["z1"]) * px, 0, h)):int(np.clip((z1 - q["z0"]) * px, 0, h)), int(np.clip((q["u0"] - u0 + 0.03) * px, 0, w)):int(np.clip((q["u1"] - u0 - 0.03) * px, 0, w))].astype(np.float32)
    if a.shape[0] < 0.15 * px or a.shape[1] < 20: return q["z0"]
    n = a.shape[0]; t = np.median(a[int(0.08 * n):max(int(0.08 * n) + 4, int(0.30 * n))].reshape(-1, 3), 0); d = np.abs(a - t).max(2); s = max(14.0, 2.2 * float(np.median(d[int(0.08 * n):max(int(0.08 * n) + 4, int(0.30 * n))]))); es = ndimage.uniform_filter1d((d < s + 0.10 * t.mean()).mean(1).astype(np.float32), max(3, int(0.02 * px)))
    malas = np.flatnonzero(es[int(0.30 * n):] < 0.45)
    if not len(malas): return q["z0"]
    k = int(0.30 * n) + int(malas[0]); lar = int(0.07 * px); seg = es[k:k + lar]                                                            # (los pliegues de abajo hacen una raya oscura: tiene que seguir siendo otra cosa siete centímetros)
    while len(seg) and seg.mean() > 0.45:
        r = np.flatnonzero(es[k + lar:] < 0.45)
        if not len(r): return q["z0"]
        k += lar + int(r[0]); seg = es[k:k + lar]
    return float(q["z1"] - k / px) if q["z1"] - k / px - q["z0"] > 0.06 else q["z0"]


def mirar(cams, w, v, H, detectar, notas, tapan=(), otros=()):
    """los estores de la ventana v de la pared w → ([dict(clase, u0, u1, z0, z1, color, capas, paso, …)], lo que se ha visto). notas(imágenes, preguntas) → {clase: probabilidad}. tapan: las cortinas y la galería que ya se han visto [(u0, u1, z0, z1, la cortina o None)]. otros: los estores de las demás ventanas, que en un mirador son iguales"""
    import comprobar
    a = np.array(w["a"], float); L = float(np.hypot(*(np.array(w["b"], float) - a))); eu = (np.array(w["b"], float) - a) / L; n = np.array([eu[1], -eu[0], 0.0]); u0, u1, z0, z1 = max(0.0, v["u0"] - 0.15), min(L, v["u1"] + 0.15), float(v["z0"]), min(H - 0.02, v["z1"] + 0.55)
    def recta(): im, _ = g.textura_nitida(cams, np.array([*(a + eu * u0), z0]), np.array([*eu, 0.0]), np.array([0, 0, 1.0]), u1 - u0, z1 - z0, normal=n, px_m=PX); return im, g.ULTIMA_MASCARA.copy()
    if v.get("_estor_visto"): return [dict(v["_estor_visto"])], "visto entre las dos hojas de la cortina"      # (26 dic)
    with g.con_crudas(cams): im, vi = recta()
    if vi.mean() < 0.35: return [], "no se ve"
    f = Image.fromarray(im); C = candidatos(detectar(f, TEXTOS), u1 - u0, z1 - z0, v, u0, z0, z1); h_, w_ = im.shape[:2]; R = []; dice = []; casi = []; m = 0.05
    for q in C[:6]:
        r = [int(max(0, (q["u0"] - m - u0) * PX)), int(max(0, (z1 - q["z1"] - m) * PX)), int(min(w_, (q["u1"] + m - u0) * PX)), int(min(h_, (z1 - q["z0"] + m) * PX))]
        if min(r[2] - r[0], r[3] - r[1]) < 20 or vi[r[1]:r[3], r[0]:r[2]].mean() < 0.4: continue
        pisa = [k for k in tapan if max(0.0, min(q["u1"], k[1]) - max(q["u0"], k[0])) * max(0.0, min(q["z1"], k[3]) - max(q["z0"], k[2])) > 0.4 * (q["u1"] - q["u0"]) * (q["z1"] - q["z0"])]
        if any(k[4] is None for k in pisa): dice.append("ahí hay una galería"); continue
        N = notas([Image.fromarray(im[r[1]:r[3], r[0]:r[2]].copy())], QUE); s = sum(N[k] for k in CLASES); k = max(CLASES, key=lambda k: N[k]); dice.append(f"{q['u1'] - q['u0']:.2f} × {q['z1'] - q['z0']:.2f} m: {s:.2f} de estor ({k} {N[k]:.2f}; cortina {N['cortina']:.2f}), voto {q['voto']:.2f}")
        q = dict(q, notas=N, nota=float(s), area=(q["u1"] - q["u0"]) * (q["z1"] - q["z0"]))
        if any(q["z0"] > z["z1"] - 0.12 and min(q["u1"], z["u1"]) - max(q["u0"], z["u0"]) > 0.5 * (q["u1"] - q["u0"]) for z in R): continue      # encima de otro no hay otro: es el techo o el cajón
        q["fuera"] = [k[4] for k in pisa]                                     # la «cortina» que se había puesto ahí es el estor…
        if pisa and (s < 0.7 or N["cortina"] > 0.15):                         # …si está muy claro
            dice.append("ahí hay una cortina")
            if s >= 0.4 and N["cortina"] < 0.5 * s: casi.append(q)
            continue
        if q["voto"] >= 0.32 and s >= 0.35 and N["cortina"] <= 1.3 * s and s * 0.7 + q["voto"] * 0.6 >= float(CFG.get("estor_minimo", 0.62)): R.append(q)
        elif s >= 0.25 and N["cortina"] <= 1.3 * s: casi.append(q)
    R += [q for q in casi if any(abs(q["z0"] - z["z0"]) < 0.12 and abs(q["z1"] - z["z1"]) < 0.12 and abs((q["u1"] - q["u0"]) - (z["u1"] - z["u0"])) < 0.25 for z in R)]      # el de al lado, igual y a la misma altura
    if not R: R = [q for q in casi if q["voto"] >= 0.30 and any(abs(q["z0"] - e["z0"]) < 0.15 and abs(q["z1"] - e["z1"]) < 0.15 and q["notas"][e["clase"]] > 0.25 for e in otros)][:1]
    if not R: return [], "; ".join(dice) or "sin estor"
    F = comprobar.fotos(cams, comprobar.en_pared(w, dict(u0=min(q["u0"] for q in R), u1=max(q["u1"] for q in R), z0=min(q["z0"] for q in R), z1=min(H - 0.02, max(q["z1"] for q in R)))), 0.06, 4); NF = notas(F, QUE) if F else {k: 0.0 for k in QUE}; tot = sum(q["area"] for q in R)
    if F and sum(NF[k] for k in CLASES) < 0.22: return [], "; ".join(dice) + f"; en las fotos sueltas no lo es ({sum(NF[k] for k in CLASES):.2f})"      # una ventana quemada por el sol, con visillo, parecía un estor blanco
    pt = {k: sum(q["area"] * q["notas"][k] / max(0.05, q["nota"]) for q in R) / tot + NF[k] / max(0.05, sum(NF[j] for j in CLASES)) for k in CLASES}; kc = max(CLASES, key=lambda k: pt[k]); dice.append("en las fotos " + ", ".join(f"{k} {NF[k]:.2f}" for k in CLASES if NF[k] > 0.05))      # los de una ventana son iguales
    im2 = recta()[0] if any((getattr(c, "dir_crudas", None) or c.dir_fotos) != c.dir_fotos for c in cams) else im; out = []
    for q in R:
        if kc in ("romano", "enrollable"):
            z_ = hasta_donde(im, q, u0, z1, PX); q["z0"] = z_ if z_ - q["z0"] > 0.18 else q["z0"]      # (unos centímetros son los pliegues de abajo)
        e = dict(clase=kc, u0=round(max(0.0, q["u0"]), 3), u1=round(min(L, q["u1"]), 3), z0=round(q["z0"], 3), z1=round(H if q["z1"] > z1 - 0.02 else q["z1"], 3), color=color(im2, q, u0, z1, PX, v, w.get("color_liso"), kc), nota=round(q["nota"], 2), voto=round(q["voto"], 2), _fuera=q["fuera"]); sube = e["z0"] - v["z0"]
        if e["z0"] < v["z0"] + 0.06: e["z0"] = round(v["z0"] + 0.01, 3)
        if kc == "romano": e["capas"] = int(np.clip(round(sube / 0.25) + 1, 2, 5)) if sube > 0.12 else 1
        if kc == "veneciana":
            p = paso_de_lamas(im[int((z1 - min(q["z1"], z1)) * PX):int((z1 - q["z0"]) * PX), int((q["u0"] - u0) * PX):int((q["u1"] - u0) * PX)], PX); e["paso"] = round(float(np.clip(p[0], 0.018, 0.065)), 4) if p else 0.025
        out.append(e)
    if len(out) > 1:                                                          # y de la misma tela
        c = [int(x) for x in np.median([e["color"] for e in out], 0)]
        for e in out: e["color"] = list(c)
    if CFG.get("estor_sin_azul", True) and any(e["color"][2] >= 1.03 * e["color"][0] for e in out):      # (25 dic) a contraluz sale del color de la calle
        import cortinas
        nc = notas([Image.fromarray(np.ascontiguousarray(im2))], {k: [f"a {k} window blind", f"{k} vertical blinds hanging in front of a window"] for k in cortinas.CLARO})
        for e in out: c0 = e["color"]; e["color"] = cortinas.sin_azul(c0, nc); dice.append(f"color {c0} → {e['color']} ({max(nc, key=nc.get)})") if c0 != e["color"] else None
        if kc in ("romano", "enrollable") and max(e["z0"] for e in out) - min(e["z0"] for e in out) < 0.12:
            zm = round(float(np.median([e["z0"] for e in out])), 3)
            for e in out: e["z0"] = zm
    return out, "; ".join(dice)


def poner(t, esc, cams, detectar):
    """→ w["estores"] en cada pared y v["estor"] en su ventana. Dos vueltas: en la segunda, las ventanas dudosas se miran sabiendo lo que llevan las demás"""
    import plantas, verificador
    TI = esc.get("techo_inclinado"); H = float(TI["alto"]) if TI else float(esc["medidas"]["alto"]); M = verificador._siglip(); nt = lambda F, Q: plantas._notas(M, F, Q); V = []; todos = []
    for w in esc["paredes"]:
        w.pop("estores", None)
        for v in w.get("ventanas") or []: v.pop("estor", None); V.append((w, v))
    def tapan(w):
        a = np.array(w["a"], float); eu = np.array(w["b"], float) - a; eu /= max(1e-6, float(np.hypot(*eu))); T = [(q["u0"], q["u1"], q["z0"], q["z1"], None) for q in w.get("galerias") or []]
        for o in esc["objetos"]:                                              # las cortinas que ya se han visto de frente en esta pared
            b = o["caja"]; p = np.array([b["cx"], b["cy"]]) - a
            if o["tipo"] == "cortina" and o.get("desde_fotos") and abs(p @ [eu[1], -eu[0]]) < 0.25: T.append((p @ eu - max(b["sx"], b["sy"]) / 2, p @ eu + max(b["sx"], b["sy"]) / 2, b["z0"], b["z1"], o))
        return T
    memoria = {}                                                              # (lo que ve el detector en cada imagen no cambia de una vuelta a otra)
    def det(f, x): k = hash(f.tobytes()); memoria[k] = memoria.get(k) or detectar(f, x); return memoria[k]
    for vuelta in (1, 2):
        for w, v in V:
            if v.get("estor") or vuelta == 2 and (not todos or not v.get("_duda")): continue
            R, dice = mirar(cams, w, v, H, det, nt, tapan(w), todos); v["_duda"] = "de estor" in dice
            if R:
                fu = [o for e in R for o in e.pop("_fuera", [])]
                if fu: esc["objetos"][:] = [o for o in esc["objetos"] if not any(o is z for z in fu)]; t.log(f"{w['nombre']}: {len({id(z) for z in fu})} cortina(s) que eran el estor, fuera")
                v["estor"] = True; w.setdefault("estores", []).extend(R); todos += R
                for e in R: t.log(f"{w['nombre']}: {e['clase']} de {e['u1'] - e['u0']:.2f} m, de {e['z1']:.2f} a {e['z0']:.2f} m de alto, {e['color']}" + (f", {e['capas']} pliegues" if e.get("capas") else "") + (f", una lama cada {e['paso'] * 1000:.0f} mm" if e.get("paso") else "") + f" ({dice})")
            elif vuelta == 1: t.log(f"{w['nombre']}: ventana sin estor ({dice})")
    for w, v in V: v.pop("_duda", None); v.pop("_estor_visto", None)
    return len(todos)
