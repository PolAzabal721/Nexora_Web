"""(31 dic, Pol: «es súper rígido todo») Cómo de blando se ve cada sofá: de 0 (recto y tenso) a 1 (hundido, o con una funda arrugada). Todos salían igual de tiesos.
Ordenados por esta nota, 74 asientos de más de 40 casas van de los rectos de diseño (0,08-0,25) a los de cojines gordos (0,35-0,6), los hundidos (0,6-0,8) y los de funda o manta por encima (0,85-0,99)."""
import numpy as np

QUE = {"firme": ["a firm tailored sofa with smooth tight upholstery", "a neat boxy sofa with flat cushions"], "blanda": ["a soft sofa with plump sagging cushions", "a comfortable sofa with soft rounded cushions"],
       "arrugada": ["an old slouchy sofa with wrinkled crumpled upholstery", "a sofa with a loose wrinkled cover"]}


def nota(n): return round(float(np.clip(0.5 * n["blanda"] + n["arrugada"], 0, 1)), 2)


def poner(t, objs, cams, X, notas=None):
    """a sofás y sillones: o["blandura"] → cuántos"""
    k = 0
    if notas is None:
        import plantas, verificador as ve
        def notas(o):
            F = [f[0].convert("RGB") for f in ve.recortes(cams, o, X, n=3)]; return plantas._notas(ve._siglip(), F, QUE) if F else None
    for o in objs:
        if o["tipo"] not in ("sofa", "sillon"): continue
        n = notas(o)
        if n: o["blandura"] = nota(n); k += 1; t.log(f"{o.get('nombre')}: blandura {o['blandura']:.2f} (" + ", ".join(f"{a} {b:.2f}" for a, b in n.items()) + ")")
    return k
