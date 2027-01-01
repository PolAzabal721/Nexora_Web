"""(1 ene) La madera de pino con nudos. Entre las chapas del catálogo no hay ninguna con nudos: los armarios de pino salían de bambú o de roble liso. SigLIP mira las fotos de cada mueble de madera y dice si es pino con nudos;
si lo es, lleva la tabla de pino barnizado de Poly Haven (coated_pine_02, CC0), teñida con su color. Los del mismo tono de la misma casa van juntos: en una cocina, a unas puertas se les ven los nudos y a otras no."""
import numpy as np

TABLA = "coated_pine_02"
QUE = {"pino": ["knotty pine wood furniture with visible dark knots", "a pine wood cabinet with knots in the wood"], "lisa": ["a smooth oak or walnut veneer cabinet without knots", "plain wood laminate furniture"], "otra": ["a painted white cabinet", "a cabinet with cluttered objects on it", "a metal or plastic appliance"]}
TIPOS = ("armario", "mueble_bajo", "mesita", "estanteria", "comoda")


def cuales(N, colores, solo=0.62, juntos=0.35, cerca=30):
    """N: lo que dice cada uno (0 a 1); colores: el suyo → índices de los que son de pino: los claros y los de su mismo tono que no digan lo contrario"""
    si = {i for i, v in enumerate(N) if v >= solo}; c = [np.array(q, float) for q in colores]
    return sorted(si | {i for i, v in enumerate(N) if v >= juntos and any(np.abs(c[i] - c[j]).max() < cerca for j in si)})


def de_pino_claro(m):
    """la tabla de la muestra está teñida de naranja, casi sin azul (154, 83, 5): al llevarla al color de un pino claro, el azul se multiplicaba por veinte y salía ruido. Se queda su dibujo sobre un tono de pino natural, con los nudos más tostados"""
    import os
    from PIL import Image
    if not m.get("color") or not os.path.exists(m["color"]): return m
    f = os.path.join(os.path.dirname(m["color"]), "claro_" + os.path.splitext(os.path.basename(m["color"]))[0] + ".jpg")
    if not os.path.exists(f):
        a = np.asarray(Image.open(m["color"]).convert("RGB")).astype(np.float32) @ np.array([.3, .59, .11], np.float32); g = np.clip(a / max(1.0, float(a.mean())), 0.05, 1.6)[..., None]; Image.fromarray(np.clip(np.array([205, 162, 112], np.float32) * g ** np.array([0.72, 0.85, 1.05], np.float32), 0, 255).astype(np.uint8)).save(f, quality=94)
    return dict(m, color=f, media=[int(v) for v in np.asarray(Image.open(f).resize((64, 64))).reshape(-1, 3).mean(0)])


def poner(t, esc, cams, X, notas=None):
    """→ cuántos muebles se pasan a pino"""
    calido = lambda c: c[0] > 1.08 * c[1] > 1.08 * 1.08 * c[2]; L = [o for o in esc["objetos"] if o["tipo"] in TIPOS and not o.get("blanco") and (o.get("madera") or calido(o.get("color_frente") or o["color"]))]
    if not L: return 0
    if notas is None:
        import plantas, verificador
        M = verificador._siglip(); notas = []
        for o in L:
            F = [f[0] for f in verificador.recortes(cams, o, X, n=4)]; notas.append(float(plantas._por_foto(M, F, QUE)[:, 0].mean()) if F else 0.0)
    notas = [v if o.get("madera") or v >= 0.75 else 0.0 for o, v in zip(L, notas)]      # el que no se ha visto de madera (un armario entero pasaba por lacado en crema), solo si los nudos se ven claros
    K = cuales(notas, [o.get("color_frente") or o["color"] for o in L])
    if not K: return 0
    import catalogo
    E = esc.setdefault("materiales", {})
    for v in (True, False): E[f"cat:{TABLA}|{'v' if v else 'h'}"] = dict(de_pino_claro(catalogo.material(TABLA, vertical=v)), contraste=0.7)
    for i in K:
        L[i].update(chapa=TABLA, madera=True)
        for p in L[i].get("paneles") or []:
            if p.get("tipo") != "hueco": p["madera"] = True
    t.log(f"pino con nudos: {len(K)} de {len(L)} muebles (" + ", ".join(f"{L[i].get('nombre')} {notas[i]:.2f}" for i in K[:8]) + ")"); return len(K)
