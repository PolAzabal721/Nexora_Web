"""(24 dic) De qué son las patas de mesas y sillas. La nube casi no tiene puntos en una pata de 4 cm y los que hay cogen el color de lo de detrás: unas patas blancas salían pardas.
SigLIP mira hasta tres fotos del mueble y dice si son blancas, de madera, negras o de metal; el color exacto sigue siendo el medido si no lo contradice."""
import os, numpy as np
from comun import CFG
from PIL import Image

QUE = {"blancas": ["a {} with white painted legs", "a {} with white wooden legs"], "madera": ["a {} with wooden legs", "a {} with natural wood legs"], "negras": ["a {} with black legs", "a {} with black metal legs"],
       "metal": ["a {} with chrome metal legs", "a {} with silver steel legs"], "sin": ["a solid cabinet without legs", "a chest of drawers"]}
FORMA = {"cuatro": ["a table with four straight legs, one at each corner", "a simple rectangular table with four legs"], "te": ["a desk with two T-shaped metal legs with feet on the floor", "an office desk with a T-leg metal frame"],
         "caballete": ["a table top resting on two trestles", "a desk with A-frame trestle legs"], "pedestal": ["a table with a single central pedestal leg", "a table with one column and a round base"],
         "marco": ["a table with rectangular loop metal frame legs", "a table with U-shaped metal legs"], "cruz": ["a table with crossed X-shaped legs", "a trestle table with X-shaped ends"],
         "paneles": ["a desk with solid side panels", "a table with solid board sides instead of legs"], "cajones": ["a desk with drawers", "a chest of drawers", "a cabinet"]}
COLOR = {"blancas": (232, 230, 224), "negras": (30, 30, 32), "metal": (188, 188, 190)}


def mirar(t, objs, cams, X, tipos=("mesa", "mesita", "silla"), vistas=3):
    import torch, verificador
    M = verificador._siglip(); n_ = {"mesa": "table", "mesita": "table", "silla": "chair"}; out = {}; K = list(QUE); TX = {}
    for o in objs:
        if o["tipo"] not in tipos or o.get("estilo") in ("oficina", "cajonera", "pupitre") or (o["tipo"] == "silla" and o.get("estilo") == "butaca"): continue
        I_ = []
        try: I_ = [f[0] for f in verificador.recortes(cams, dict(o, caja=o.get("caja_vista") or o["caja"]) if o["tipo"] == "silla" else o, X, n=vistas)]
        except Exception: pass
        r = t.ruta("recortes", "obj%02d.jpg" % o["id"])
        if not I_ and os.path.exists(r): I_ = [Image.open(r).convert("RGB")]
        if not I_: continue
        nb = n_[o["tipo"]]
        if nb not in TX: TX[nb] = M["sp"](text=["This is a photo of " + q.format(nb) + "." for k in K for q in QUE[k]], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
        with torch.no_grad(): z = M["sm"](input_ids=TX[nb], **M["sp"](images=I_, return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
        i = 0; d = {}
        for k in K: d[k] = float(z[i:i + len(QUE[k])].sum()); i += len(QUE[k])
        out[o["id"]] = dict(que=d)
        if nb == "table":
            if "forma" not in TX: TX["forma"] = M["sp"](text=["This is a photo of " + q + "." for k in FORMA for q in FORMA[k]], return_tensors="pt", padding="max_length", max_length=64)["input_ids"].to(M["sdev"])
            with torch.no_grad(): z = M["sm"](input_ids=TX["forma"], **M["sp"](images=I_, return_tensors="pt").to(M["sdev"])).logits_per_image.softmax(-1).mean(0).cpu().numpy()
            i = 0; f = {}
            for k in FORMA: f[k] = float(z[i:i + len(FORMA[k])].sum()); i += len(FORMA[k])
            out[o["id"]]["forma"] = f
    return out


def misma_madera(a, m):
    """(25 dic, Pol) unas patas del color del tablero, pero más apagadas y algo más oscuras, son la misma madera a la sombra (y manchada del suelo de detrás): salían pardas"""
    sa, sm = (a[0] - a[2]) / max(1, a[0]), (m[0] - m[2]) / max(1, m[0]); return a[0] >= a[1] >= a[2] and sa > 0.35 and 0.25 * sa < sm < 0.90 * sa and 0.50 < m[0] / max(1, a[0]) < 1.08


def pie_por_puntos(o, X, C):
    """el color de lo que hay debajo del centro de una mesa redonda, entre el suelo y la tapa → [r, g, b] o None"""
    b = o["caja"]; d = np.hypot(X[:, 0] - b["cx"], X[:, 1] - b["cy"]); m = (d < 0.18 * min(b["sx"], b["sy"]) + 0.02) & (X[:, 2] > 0.10) & (X[:, 2] < b["z1"] - 0.12); return [int(v) for v in np.median(np.asarray(C)[m], 0)] if m.sum() >= 25 else None


def poner(t, objs, cams, X, C=None, IX=None):
    """pone o["patas_que"], o["patas_forma"] y el color de las patas donde las fotos lo dicen claro"""
    R = mirar(t, objs, cams, X)
    for o in objs:
        r = R.get(o["id"])
        if not r: continue
        d = r["que"]; q = max((k for k in d if k != "sin"), key=d.get); seg = d[q] / max(1e-6, 1 - d["sin"]); nom = o.get("nombre", o["tipo"])
        if o["tipo"] == "silla":                                              # en las sillas se confunde el asiento claro con las patas: solo si no hay duda
            if d[q] > 0.75 and q != "madera": o["patas_que"] = q; o["color_patas"] = list(COLOR[q]); t.log(f"{nom}: patas {q} ({d[q]:.2f})")
            continue
        if o.get("estilo") == "tv_cristal": continue
        if o.get("estilo") == "cristal":                                      # (24 dic) las de cristal llevan armazón cromado si no se ve claro otra cosa
            if d[q] > 0.6 and q in ("negras", "blancas", "madera"): o["patas_que"] = q; o["color_patas"] = list(COLOR.get(q) or o.get("color_patas") or (150, 108, 70)); t.log(f"{nom}: armazón {q} ({d[q]:.2f})")
            continue
        if o.get("estilo") == "redonda" and seg < 0.5 and C is not None and not o.get("color_patas"):      # (25 dic) un velador de caoba con un tapete blanco se dibujaba todo blanco: la columna, del color de sus puntos
            c = pie_por_puntos(o, X, C); a = o.get("color_tablero") or o["color"]
            if c and (sum(c) < 0.62 * sum(a) or max(abs(x / max(1, sum(c)) - y / max(1, sum(a))) for x, y in zip(c, a)) > 0.07): o["color_patas"] = c; o["patas_que"] = "madera" if c[0] > 1.18 * c[2] else "negras" if sum(c) < 180 else "blancas"; t.log(f"{nom}: el pie no es del color de la tapa: {c}")
            continue
        if d["sin"] > 0.45 or o.get("cajones") or o.get("paneles") or seg < 0.5: continue
        f = r.get("forma") or {}; k = max(f, key=f.get) if f else "cuatro"
        if k == "cajones" and f[k] > 0.5: continue
        k = k if k in ("te", "caballete", "pedestal", "marco", "cruz") and f[k] > 0.42 and not (k == "te" and o["caja"]["z1"] < 0.6) else "cuatro"
        if o.get("estilo") == "escritorio": o.pop("estilo")
        med = o.get("color_patas"); ce = None
        if CFG.get("patas_cerca", True) and (q in ("blancas", "negras", "metal") or k in ("cruz", "pedestal")):      # (25 dic) la mesa de caoba y la de pino salían con las patas blancas: una por poco voto y la otra porque a su alrededor hay seis sillas blancas
            try:
                import patas_cerca
                if k in ("cruz", "pedestal") and o.get("estilo") != "redonda" and len(patas_cerca.donde(o, X)) >= 3: t.log(f"{nom}: parecía de {k} ({f[k]:.2f}), pero en la nube tiene una pata en cada esquina"); k = "cuatro"
                ce = patas_cerca.mirar(o, X, cams) if q != "madera" else None
            except Exception as e_: t.log(f"{nom}: patas de cerca: {type(e_).__name__} {e_}")
        if ce:
            c_ = ce["pata"]; sa = (max(c_) - min(c_)) / max(1, max(c_)); calido = c_[0] > 1.15 * c_[2] and c_[0] >= c_[1]
            if q == "blancas" and (sa > 0.45 or max(c_) < 70) or q == "negras" and max(c_) > 140 and sa > 0.45 or q == "metal" and sa > 0.60:
                t.log(f"{nom}: patas {q} ({d[q]:.2f}), pero mirando justo en ellas son {c_} ({ce['fotos']} fotos): " + ("de madera" if calido else "negras")); q = "madera" if calido else "negras"; ta = o.get("color_tablero") or o["color"]
                if calido: med = [int(0.94 * v) for v in ta] if misma_madera(ta, c_) or ta[0] - ta[2] > 0.3 * ta[0] and max(c_) < 70 else [int(min(230, v * max(1.0, 0.5 * max(ta) / max(c_)))) for v in c_]; o["color_patas"] = med      # debajo de la mesa no da la luz: el tono es el suyo; la claridad, la del tablero
        o["patas_que"], o["patas_forma"] = q, k
        if k == "cuatro" and f.get("paneles", 0) > 0.35: o["patas_travesano"] = True      # patas unidas abajo por un travesaño: de lado parecen un costado
        if q in ("blancas", "negras", "metal"):
            c = np.array(COLOR[q], float)
            if q == "blancas" and med: m = np.array(med, float); m = m / max(1.0, m.mean()) * c.mean(); c = 0.75 * c + 0.25 * np.clip(m, 180, 250)      # casi blancas: un poco del tono medido
            o["color_patas"] = [int(v) for v in np.clip(c, 0, 250)]
        elif med is None or med[0] - med[2] < 0.2 * med[0]:                    # de madera, y lo medido no lo parece: como el tablero si es de madera, o roble
            a = o.get("color_tablero") or o["color"]; o["color_patas"] = list(a) if a[0] - a[2] > 0.2 * a[0] else [176, 138, 98]
        elif misma_madera(o.get("color_tablero") or o["color"], med): o["color_patas"] = [int(0.94 * v) for v in (o.get("color_tablero") or o["color"])]
        t.log(f"{nom}: patas {q} ({d[q]:.2f}), {k} ({f.get(k, 0):.2f}), color {med} → {o['color_patas']}")
