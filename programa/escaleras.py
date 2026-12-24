"""(24 dic) Cómo es la escalera: abierta (sin tabicas), de madera, enmoquetada o de piedra, y qué barandilla lleva. Todas se dibujaban de granito con balaustres blancos."""
QUE = {"abierta": ["an open riser wooden staircase", "a wooden staircase without risers"], "madera": ["a closed wooden staircase with risers"], "moqueta": ["a carpeted staircase"], "piedra": ["a granite or marble staircase", "a terrazzo or tiled staircase"]}
BARANDA = {"balaustres": ["a staircase railing with turned balusters", "a staircase with vertical wooden spindles"], "lamas": ["a staircase railing with wooden slats parallel to the slope"], "barras": ["a staircase with a thin black metal railing"], "cristal": ["a staircase with a glass balustrade"], "nada": ["a staircase between two walls without a railing"]}


def poner(t, objs, cams, X):
    import plantas, verificador
    for o in objs:
        if o["tipo"] != "escalera": continue
        F = [f[1] for f in verificador.recortes(cams, o, X, n=5)]
        if not F: continue
        M = verificador._siglip(); a, b = plantas._notas(M, F, QUE), plantas._notas(M, F, BARANDA); k, q = max(a, key=a.get), max(b, key=b.get); t.log(f"escalera: {k} ({a[k]:.2f}), baranda de {q} ({b[q]:.2f})")
        if a[k] > 0.45: o["clase"] = k
        if b[q] > 0.40 and q != "nada": o["baranda"] = q
        elif q == "nada" and b[q] > 0.6: o["barandilla"] = 0
