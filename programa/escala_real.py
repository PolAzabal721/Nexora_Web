# (24 dic) El tamaño de verdad. Un vídeo no dice cuántos metros hay: hasta ahora se suponía que todos los techos están a 2,50 m, y en una casa de techos altos (3,29 m en uno de los salones
# de prueba) TODO salía un 24 % más pequeño (18 m² en vez de 31). Los muebles sí se sabe lo que miden: una lavadora, 60 cm; una cama, 2 m de largo; una mesa, 75 cm de alto; una silla, 90.
# Con las medidas que Apple apuntó en 302 habitaciones (tallas.json: solo números), se busca la escala que hace que todos los muebles de la casa midan lo normal, contando también con lo
# normal en un techo y con la altura a la que se lleva el móvil. En 70 casas con su medida real conocida el error medio baja del 8,5 % al 5,6 %. Si Pol pone la altura del techo, manda esa.
import json, math, os
import numpy as np
from comun import CFG

GR = {"silla": "chair", "mesa": "table", "mesita": "table", "sofa": "sofa", "sillon": "sofa", "armario": "cabinet", "mueble_bajo": "cabinet", "estanteria": "cabinet", "cama": "bed", "electrodomestico": "electro"}
KS = np.exp(np.linspace(math.log(0.75), math.log(1.75), 201)); _T = {}


def tallas():
    if not _T: _T.update({k: np.log(np.array(v, float)) for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tallas.json"), encoding="utf8")).items()})
    return _T


def _normal(x, m, s): return -0.5 * ((x - m) / s) ** 2 - math.log(s)


def puertas_vistas(t, cams, m, O):
    """(25 dic) lo único de una casa que mide siempre lo mismo es una puerta: 2,00 m (1,98 una inglesa, 2,03 una española). Se buscan en las fotos y se miden en su pared → [(alto, peso)] con la escala de ahora"""
    import de_pie, etapa_detalle, habitacion as hb, puertas_fotos as pf
    from etapa_escena import SIN_MURO
    B, H = m["caja"], m["alto"]; z = np.load(t.ruta("nube.npz")); W = []
    try:
        PL = hb.planta(z["xyz"], z["n"], cams, B, H, [o["caja"] for o in O if o["tipo"] not in SIN_MURO])
        if PL and PL["calidad"]["area"] > 1.5 and PL["calidad"]["camara"] > 0.3: W = [dict(nombre=w["nombre"], a=w["a"], b=w["b"]) for w in hb.muros(PL)]
    except Exception as e_: t.log(f"puertas para la escala: planta: {e_}")
    if not W: return []
    xs, ys = [w["a"][0] for w in W], [w["a"][1] for w in W]; B = dict(x0=min(xs), x1=max(xs), y0=min(ys), y1=max(ys), muros=[[*w["a"], *w["b"]] for w in W])
    I = de_pie.fotos_del_borde(cams, B, tope=14, veces=2, alturas=((0.3, 1.0, 0.2), (1.0, 1.0, 0.1), (1.8, 1.0, 0.1))); R = pf.ver(cams, I, W, etapa_detalle.cajas_en_foto)
    return [(float(c["z1"]), float(c["peso"])) for c in pf.juntar(R, H, 1) if c["peso"] > 0.5 and 0.5 < c["u1"] - c["u0"] < 1.3 and (c["lejos"] is None or c["lejos"] < 0.3)]


def estimar(objetos, alturas_movil, alto=2.5, puertas=()):
    """objetos: [dict(tipo, caja, seguridad)] medidos con el techo a «alto»; alturas_movil: a qué altura iba el móvil en cada foto; puertas: [(alto, peso)] → (por cuánto hay que multiplicar, duda, muebles usados)"""
    h = np.array([0.07, 0.15, 0.15]); lt = np.log(alto * KS); L = np.log(0.8 * np.exp(_normal(lt, math.log(2.45), 0.07)) + 0.2 * np.exp(_normal(lt, math.log(2.85), 0.16))); S = []
    if len(alturas_movil): L = L + 0.5 * _normal(np.log(KS * max(0.3, float(np.median(alturas_movil)))), math.log(1.39), 0.12) + 0.5 * _normal(np.log(KS * max(0.3, float(np.percentile(alturas_movil, 85)))), math.log(1.67), 0.156)
    for o in objetos:
        g_ = GR.get(o["tipo"]); b = o["caja"]
        if g_ is None or o.get("balda") or o.get("columna") or float(o.get("seguridad", 0.7)) < 0.4: continue
        m = np.log([max(0.05, b["z1"]), max(0.05, b["sx"], b["sy"]), max(0.05, min(b["sx"], b["sy"]))]); d = (m[None] + np.log(KS)[:, None])[:, None] - tallas()[g_][None]; v = np.exp(-0.5 * ((d / h) ** 2).sum(2)).mean(1); S.append(min(1.0, float(o.get("seguridad", 0.7))) * np.log(v / (np.prod(h) * 15.7) + 0.03))
    if S: L = L + 0.7 * min(1.0, 6.0 / len(S)) * np.sum(S, 0)                 # (con muchos muebles parecidos, no cuentan como pruebas independientes)
    for z, p in sorted(puertas, key=lambda q: -q[1])[:3]:                     # (25 dic) cuanto mejor vista, más se le cree; siempre con la posibilidad de que no sea una puerta normal (la de un armario, la mitad tapada)
        s, raro = 0.018 + 0.012 / max(0.5, p), 0.12 if p > 0.8 else 0.3; x = np.log(z * KS); L = L + np.log((1 - raro) * np.exp(_normal(x, math.log(2.0), s)) + raro * 4.0)
    q = np.exp(L - L.max()); q /= q.sum(); lk = np.log(KS); m = float((q * lk).sum()); return math.exp(m), float(np.sqrt((q * (lk - m) ** 2).sum())), len(S)


def _caja(b, k):
    for q in ("cx", "cy", "sx", "sy", "z0", "z1", "x0", "x1", "y0", "y1"):
        if isinstance(b.get(q), (int, float)): b[q] = float(b[q] * k)
    return b


def reescalar(t, k):
    """todo lo medido hasta ahora (nube, cámaras, habitación, muebles), multiplicado por k"""
    z = dict(np.load(t.ruta("nube.npz"))); z["xyz"] = (z["xyz"] * k).astype(np.float32); np.savez_compressed(t.ruta("nube.npz"), **z)
    C = t.leer("camaras.json")
    for c in C: c["R"] = (np.array(c["R"]) / k).tolist(); c["C"] = (np.array(c["C"]) * k).tolist(); c["escala"] = float(c.get("escala", 1.0) * k)
    t.escribir("camaras.json", C); m = t.leer("medidas.json"); _caja(m["caja"], k)
    for q in ("alto", "ancho", "fondo", "zf", "escala"):
        if isinstance(m.get(q), (int, float)): m[q] = float(m[q] * k)
    for e in m.get("espejos") or []: e.update({q: float(e[q] * k) for q in ("d", "u0", "u1", "z0", "z1")})
    m["escala_por_muebles"] = float(m.get("escala_por_muebles", 1.0) * k); t.escribir("medidas.json", m)
    O = t.leer("objetos.json", [])
    for o in O:
        _caja(o["caja"], k)
        if isinstance(o.get("patas"), dict): o["patas"] = {q: (v * k if isinstance(v, (int, float)) and not isinstance(v, bool) else [x * k for x in v] if isinstance(v, list) else v) for q, v in o["patas"].items()}
    t.escribir("objetos.json", O); E = t.leer("estorbos.json", [])
    if E: t.escribir("estorbos.json", [_caja(e, k) for e in E])
    return O


def corregir(t):
    """si nadie ha dicho la altura del techo y los muebles dicen claramente que la casa es más grande (o más pequeña), se corrige. → factor aplicado (1 si no se toca)"""
    m = t.leer("medidas.json")
    if not CFG.get("escala_por_muebles", True) or t.estado().get("altura_techo_usuario") or m.get("escala_por_muebles"): return 1.0
    O = t.leer("objetos.json", []); C = t.leer("camaras.json"); PU = []
    if CFG.get("escala_por_puertas", True):
        try:
            import geometria as g
            PU = puertas_vistas(t, g.camaras(t), m, O)
        except Exception as e_: t.log(f"puertas para la escala: {e_}")
    k, duda, n = estimar(O, [c["C"][2] for c in C], m["alto"], PU)
    t.log(f"tamaño real: los {n} muebles, el techo, la altura del móvil" + (f" y {len(PU)} puerta(s) de " + " y ".join(f"{z:.2f} m (peso {p:.1f})" for z, p in PU) if PU else "") + f" dicen × {k:.3f} (± {duda:.1%}); techo {m['alto']:.2f} → {m['alto'] * k:.2f} m")
    if abs(math.log(k)) < (0.015 if PU and duda < 0.03 else float(CFG.get("escala_minima", 0.04))) or n < 2 and not PU: return 1.0
    reescalar(t, k); t.mensaje(f"Tamaño corregido por las medidas de los muebles: techo {m['alto'] * k:.2f} m"); return k
