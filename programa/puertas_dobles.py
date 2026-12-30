"""(30 dic) La puerta doble: dos hojas de 80 cm que cierran un salón. El detector la ve entera, pero todo lo que pasa de 1,25 m de ancho se tiraba por no medir como una puerta, y la pared del comedor salía lisa."""
import numpy as np

QUE = {"doble": ["a pair of closed double doors", "white panelled double doors with two handles in the middle", "closed wooden double doors"], "una": ["a single closed door"], "cristal": ["french doors with glass panes", "a glass patio door", "sliding glass doors"],
       "armario": ["a fitted wardrobe with doors", "a tall cabinet", "sliding wardrobe doors"], "paso": ["an open doorway to another room"], "pared": ["a plain wall", "a window", "a curtain", "a radiator", "a fireplace"]}


def candidatas(h, L, H, ven=(), pue=()):
    """los recuadros que miden como dos hojas → el mejor de cada sitio"""
    S = []
    for q in sorted((q for k in ("puerta", "ventana", "dudosos") for q in h.get(k) or []), key=lambda q: -q["voto"]):
        an = q["u1"] - q["u0"]
        if q["voto"] < 0.30 or not 1.25 < an < 2.3 or q["z1"] < 1.75 or q["z0"] > 0.45 or q["z1"] > H - 0.05 or q.get("lleno", 1) < 0.5 or q["u0"] < 0.02 or q["u1"] > L - 0.02: continue
        pi = lambda r: max(0.0, min(q["u1"], r["u1"]) - max(q["u0"], r["u0"]))
        if any(pi(r) > 0.3 * an for r in S) or any(pi(r) > 0.15 for r in ven if r["z0"] < 1.0): continue
        if sum(pi(r) for r in pue) > 0.75 * an and len([r for r in pue if pi(r) > 0.2]) > 1: continue      # ya estaban las dos
        S.append(q)
    return S


def junta(im, px, q, H):
    """por dónde se parten las dos hojas: la raya de arriba abajo más marcada cerca del medio → u, en metros de la pared"""
    m = (q["u0"] + q["u1"]) / 2; an = q["u1"] - q["u0"]; r = im[max(0, int((H - q["z1"] + 0.15) * px)):int((H - max(0.5, q["z0"] + 0.4)) * px)].astype(float).mean(2); a, b = int((m - 0.12 * an) * px), int((m + 0.12 * an) * px); k = max(2, int(0.025 * px))
    if r.shape[0] < 20 or a - k < 0 or b + k >= r.shape[1]: return m
    d = np.array([np.median(np.minimum(r[:, x - k] - r[:, x], r[:, x + k] - r[:, x])) for x in range(a, b)])      # más oscura que lo que tiene a los dos lados, en casi toda su altura
    return (a + int(d.argmax())) / px if d.max() > 3 and d.max() > 3 * max(0.5, float(np.median(np.abs(d)))) else m


def mirar(w, h, ven, pue, im, px, H, objs_u=(), notas=None, log=print):
    """→ (ventanas, puertas) con cada doble puesta como dos hojas. objs_u: [(u0, u1, tipo)] de lo que hay delante"""
    L = float(np.hypot(w["b"][0] - w["a"][0], w["b"][1] - w["a"][1])); pue = list(pue)
    for q in candidatas(h, L, H, ven, pue):
        an = q["u1"] - q["u0"]
        if any(o[2] in ("armario", "estanteria", "electrodomestico") and min(q["u1"], o[1]) - max(q["u0"], o[0]) > 0.35 * an for o in objs_u): continue      # son las del armario
        t = im[max(0, int((H - q["z1"] - 0.05) * px)):int((H - q["z0"]) * px), max(0, int((q["u0"] - 0.05) * px)):int((q["u1"] + 0.05) * px)]
        if min(t.shape[:2]) < 30: continue
        n = notas(t, QUE); si = n["doble"]; k = max(n, key=n.get); ti = f"{w.get('nombre')}: puerta de {an:.2f} × {q['z1']:.2f} m, de {q['u0']:.2f} a {q['u1']:.2f}"
        if k != "doble" or si < 0.5: log(f"{ti}: doble no ({si:.2f}; parece {k}, {n[k]:.2f})"); continue
        u = junta(im, px, q, H); z1 = float(np.clip(q["z1"], 1.90, min(2.25, H - 0.10))); log(f"{ti}: es doble ({si:.2f}), se parte en {u:.2f}")
        pue = [r for r in pue if min(q["u1"], r["u1"]) - max(q["u0"], r["u0"]) < 0.15]; pue += [dict(u0=float(q["u0"]), u1=float(u), z0=0.0, z1=z1, voto=q["voto"], hoja="izq"), dict(u0=float(u), u1=float(q["u1"]), z0=0.0, z1=z1, voto=q["voto"], hoja="der")]
    return list(ven), pue


def tirador(im, W, H, hoja, detectar):
    """im: la hoja de frente (W × H m). Las dobles suelen llevar un asa de pie junto al medio, no una manilla → dict(tipo="asa", z, alto, color, lado) o None"""
    from PIL import Image
    me = None
    for _, s, u0, u1, v0, v1 in detectar(Image.fromarray(np.ascontiguousarray(im)), ("door handle. door knob.",)):
        an, al, u, z = (u1 - u0) * W, (v1 - v0) * H, (u0 + u1) / 2, (v0 + v1) / 2 * H
        if s < 0.25 or not 0.08 < al < 0.45 or an > 0.75 * al or not 0.7 < z < 1.4 or (u < 0.72 if hoja == "izq" else u > 0.28): continue
        if me is None or s > me[0]: me = (s, z, al, (u0, u1, v0, v1))
    if me is None: return None
    h, w = im.shape[:2]; u0, u1, v0, v1 = me[3]; t = im[int((1 - v1) * h):int((1 - v0) * h) + 1, int(u0 * w):int(u1 * w) + 1].reshape(-1, 3).astype(float); d = np.abs(t - np.median(im[::4, ::4].reshape(-1, 3), 0)).sum(1); c = np.median(t[d >= np.percentile(d, 75)], 0)      # lo que menos se parece a la hoja
    return dict(tipo="asa", z=round(float(me[1]), 3), alto=round(float(np.clip(me[2], 0.10, 0.35)), 3), color=[int(v) for v in c], lado=int(hoja == "izq"))


def hermanar(pue):
    """las dos hojas son iguales y una es el espejo de la otra: mandan los plafones (o los cristales) de la que los tiene más centrados, y el asa va a la misma altura"""
    n = 0
    for i in pue:
        if i.get("hoja") != "izq": continue
        d = next((q for q in pue if q.get("hoja") == "der" and abs(q["u0"] - i["u1"]) < 0.02), None)
        if d is None: continue
        def torcida(q):
            P = q.get("plafones") or q.get("cristales"); an = q["u1"] - q["u0"]
            return 9.0 if not P else abs(min(p[0] for p in P) - (an - max(p[1] for p in P)))
        a, b = (i, d) if torcida(i) <= torcida(d) else (d, i); an, bn = a["u1"] - a["u0"], b["u1"] - b["u0"]
        for k in ("plafones", "cristales"):
            if a.get(k): b[k] = [[round((an - p[1]) * bn / an, 3), round((an - p[0]) * bn / an, 3), p[2], p[3]] for p in a[k]]
            else: b.pop(k, None)
        if a.get("estilo"): b["estilo"] = a["estilo"]
        if a.get("color"): b["color"] = list(a["color"])
        if a.get("cerco"): b["cerco"] = list(a["cerco"])
        M = [q["manilla"] for q in (i, d) if q.get("manilla")]; asa = [m for m in M if m.get("tipo") == "asa"]; m = max(asa or M, key=lambda m: m.get("alto", 0)) if M else None
        if m: i["manilla"], d["manilla"] = dict(m, lado=1), dict(m, lado=0)
        n += 1
    return n
