"""(24 dic) El sofá, medido en sus fotos: su frente y su asiento se enderezan y se leen las juntas entre cojines del asiento (cuántas plazas tiene de verdad y dónde se parten),
la altura del cojín y del faldón, y las patas. Antes salía siempre un cojín cada 72 cm."""
import numpy as np
from scipy import ndimage
import geometria as g
import cojines


def vistas(o, cams, px=300):
    """→ (frente, máscara, asiento desde arriba, máscara) con la u hacia la derecha de quien mira el sofá de frente"""
    c0, ex, ad, L, F = cojines.ejes(o); b = o["caja"]; up = np.array([0, 0, 1.0]); de = np.cross(np.array([*(-ad), 0.0]), up)[:2]; P0 = c0 + ad * (F - 0.02) - de * L; e3 = np.array([*de, 0.0])
    f, c1 = g.textura_nitida(cams, np.array([*P0, b["z0"]]), e3, up, 2 * L, 0.62, normal=np.array([*ad, 0.0]), px_m=px, max_cams=6); m1 = g.ULTIMA_MASCARA.copy() if c1 else np.zeros(f.shape[:2], bool)
    a, c2 = g.textura_nitida(cams, np.array([*P0, b["z0"] + 0.46]), e3, np.array([*(-ad), 0.0]), 2 * L, max(0.4, 2 * F - 0.35), normal=up, px_m=px, max_cams=6); m2 = g.ULTIMA_MASCARA.copy() if c2 else np.zeros(a.shape[:2], bool)
    return f, m1, a, m2, float(np.sign(de @ ex))


def rayas(im, m, px):
    """por columnas, cuánto se parece a una junta: una raya vertical oscura de 1 a 3 cm, en la mayoría de las filas (en niveles de gris; NaN si no se ve)"""
    a = ndimage.gaussian_filter(im.astype(np.float32).mean(2), (0.004 * px, 0.003 * px)); d = max(3, int(0.022 * px)); r = np.full(a.shape, np.nan, np.float32); r[:, d:-d] = (a[:, 2 * d:] + a[:, :-2 * d]) / 2 - a[:, d:-d]; r[~m] = np.nan; v = np.isfinite(r).mean(0) > 0.5
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); s = np.nanmedian(r, 0)
    s[~v] = np.nan; return s


def juntas(f, m1, a, m2, px, alto_asiento=0.46):
    """→ posiciones (de 0 a 1) de las juntas entre los cojines del asiento, o None si no se ve claro"""
    h, w = m1.shape; z = lambda q: int(np.clip(h - q * px, 0, h)); s = rayas(f[z(alto_asiento + 0.02):z(alto_asiento - 0.13)], m1[z(alto_asiento + 0.02):z(alto_asiento - 0.13)], px)
    if m2.mean() > 0.3: s2 = rayas(a[-int(0.32 * px):], m2[-int(0.32 * px):], px)                          # el borde delantero del asiento visto desde arriba (la última fila es la de delante)
    else: s2 = np.full(w, np.nan)
    if np.isfinite(s).mean() < 0.55: return None
    k = max(3, int(0.05 * px)); M = lambda q: ndimage.maximum_filter1d(np.where(np.isfinite(q), q, -99), k); A, B = M(s), M(s2); ru = np.nanmedian(np.abs(s - np.nanmedian(s))) + 0.5; nota = np.where(B > -50, np.maximum(A, 0) + 0.7 * np.maximum(B, 0), 1.3 * np.maximum(A, 0)); P = []
    for x in np.argsort(-nota):
        if nota[x] < max(7.0, 4.5 * ru): break
        if min(x, w - x) < 0.30 * px or any(abs(x - y) < 0.36 * px for y in P): continue
        P.append(int(x))
        if len(P) == 5: break
    return sorted(P)


def franjas(f, m, px):
    """las rayas horizontales del frente: dónde acaba el cojín y empieza el faldón, y dónde acaba el faldón (debajo, patas o sombra) → (z del faldón arriba, z del faldón abajo) o None"""
    a = ndimage.gaussian_filter1d(f.astype(np.float32).mean(2), 0.004 * px, axis=0); h, w = a.shape; per = np.array([np.median(a[r][m[r]]) if m[r].mean() > 0.4 else np.nan for r in range(h)]); z = lambda r: (h - r) / px; d = max(3, int(0.018 * px))
    r1 = [((per[r - d] + per[r + d]) / 2 - per[r], r) for r in range(d, h - d) if 0.22 < z(r) < 0.40 and np.isfinite(per[[r - d, r, r + d]]).all()]
    zs = z(max(r1)[1]) if r1 and max(r1)[0] > 3.5 else None
    r2 = [(per[r - d] - per[r + d], r) for r in range(d, h - d) if 0.05 < z(r) < (zs or 0.3) - 0.06 and np.isfinite(per[[r - d, r + d]]).all()]
    zb = z(max(r2)[1]) if r2 and max(r2)[0] > 14 else None
    return zs, zb


def brazo(f, m, px, L):
    """(24 dic) ancho del brazo en el frente: la raya entre el brazo y el cojín del asiento, a la misma distancia de los dos lados → metros o None"""
    h, w = m.shape; z = lambda q: int(np.clip(h - q * px, 0, h)); s = rayas(f[z(0.50):z(0.34)], m[z(0.50):z(0.34)], px); a, b = int(0.07 * px), int(min(0.36, 0.2 * L) * px)
    if np.isfinite(s).mean() < 0.5 or b - a < 10: return None
    q = np.where(np.isfinite(s), s, -99); I, D = q[a:b], q[::-1][a:b]; i, d = int(I.argmax()), int(D.argmax()); ru = np.nanmedian(np.abs(s - np.nanmedian(s))) + 0.5; u = max(6.0, 3.5 * ru)
    if I[i] > u and D[d] > u and abs(i - d) < 0.05 * px: return float((i + d) / 2 + a) / px
    return None


ESTILO = {"mullido": ["an overstuffed leather sofa with thick padded arms", "a chunky sofa with fat soft arms", "a puffy recliner sofa"], "rollo": ["a traditional sofa with rounded scroll arms", "a sofa with rolled arms", "an english roll arm sofa", "a howard style sofa with low set back arms"],
          "recto": ["a modern sofa with straight square arms", "a sofa with boxy track arms"], "fino": ["a mid-century sofa with thin slim arms"], "madera": ["an armchair with exposed wooden arms"], "sin": ["an armless sofa"], "chester": ["a chesterfield sofa with button tufting"]}
PATAS = {"torneadas": ["a sofa with turned wooden legs", "a sofa with carved wooden feet"], "conicas": ["a sofa on tall tapered wooden legs"], "tacos": ["a sofa with short block feet", "a sofa with small square feet"], "metal": ["a sofa with metal legs"],
         "suelo": ["a sofa that sits directly on the floor with no visible legs", "a sofa with a fabric skirt down to the floor"]}


def estilo(t, o, cams, X):
    """de qué estilo es (brazos y patas), por sus fotos: pone o["sofa_estilo"] y o["sofa_patas"] si se ve claro"""
    import verificador, plantas
    F = [f[0] for f in verificador.recortes(cams, o, X, n=3)]
    if not F: return
    M = verificador._siglip(); a, b = plantas._notas(M, F, ESTILO), plantas._notas(M, F, PATAS); k = max(a, key=a.get); q = max(b, key=b.get)
    if k in ("mullido", "recto") and a["rollo"] > 0.30 and b["torneadas"] > 0.35: k = "rollo"                # patas torneadas y brazos que podrían ser de rollo: el inglés de siempre
    if a[k] < 0.34: return
    o["sofa_estilo"] = k
    if b[q] > 0.36: o["sofa_patas"] = q
    t.log(f"{o.get('nombre')}: brazos {k} ({', '.join(f'{x} {v:.2f}' for x, v in sorted(a.items(), key=lambda z: -z[1])[:3])}), patas {o.get('sofa_patas', '¿?')} ({q} {b[q]:.2f})")


def medir(t, o, cams, px=300):
    f, m1, a, m2, sg = vistas(o, cams, px); L = max(o["caja"]["sx"], o["caja"]["sy"]) if False else o["caja"]["sx"]
    if m1.mean() < 0.4: return None
    J = juntas(f, m1, a, m2, px); zs, zb = franjas(f, m1, px); w = m1.shape[1]; d = {}
    if J is not None:
        c = [0.0] + [x / w for x in J] + [1.0]; an = np.diff(c) * L; de = an[1:-1] if len(an) > 2 else an
        if len(J) and (max(an) > 2.1 * min(an) or min(an) < 0.42): J = None                                # partes muy desiguales: no son las juntas
        elif len(J) == 0 and L > 1.75: J = None                                                        # un sofá grande de una sola pieza es raro: seguramente no se ve
    if J is not None: u = [x / w for x in J]; d["juntas"] = [round(v if sg > 0 else 1 - v, 3) for v in (u if sg > 0 else u[::-1])]; d["plazas"] = len(J) + 1
    br = brazo(f, m1, px, L)
    if br: d["brazo"] = round(br, 3)
    if zs: d["z_asiento"] = round(zs, 3)
    if zb: d["z_faldon"] = round(zb, 3)
    if not d: return None
    o["sofa"] = d; t.log(f"{o.get('nombre')}: " + (f"{d['plazas']} cojines de asiento" if "plazas" in d else "juntas no claras") + (f", faldón de {zb or 0.06:.2f} a {zs:.2f} m" if zs else "") + (f", brazos de {100 * br:.0f} cm" if br else ""))
    return d
