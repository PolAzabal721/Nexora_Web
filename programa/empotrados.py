"""(31 dic, Pol: «los muebles están como metidos en la pared y solo hay un agujero en medio») El frente de obra: una pared entera adelantada, de suelo a techo, con los armarios a ras y, a veces, un hueco donde va un tocador o un espejo. Se dibujaban muebles sueltos arrimados a la pared del fondo.
En la nube es un plano a la misma distancia del fondo por encima, por debajo y entre los armarios."""
import math
import numpy as np
from scipy import ndimage
from comun import CFG

DU, DZ = 0.05, 0.10


def lados(paredes):
    """los tramos que están en la misma recta y miran al mismo lado, juntos (la esquina del propio armario parte la pared en cinco) → [(origen, dirección, hacia dentro, largo)]"""
    G = []
    for w in paredes:
        a, b = np.array(w["a"][:2], float), np.array(w["b"][:2], float); L = float(np.hypot(*(b - a)))
        if L < 0.25: continue
        e = (b - a) / L; n = np.array([e[1], -e[0]]); g = next((g for g in G if g[1] @ e > 0.995 and abs((a - g[0]) @ g[2]) < 0.06), None); s = lambda o: sorted(((a - o) @ g[1], (b - o) @ g[1]))
        if g is None: G.append([a, e, n, 0.0, L]); continue
        p, q = s(g[0]); g[3], g[4] = min(g[3], p), max(g[4], q)
    return [(g[0] + g[1] * g[3], g[1], g[2], g[4] - g[3]) for g in G]


def mapa(X, a, e, n, L, H):
    """a qué distancia del fondo está lo que se ve en cada palmo → (distancias [alto, largo], NaN donde no hay puntos)"""
    p = X[:, :2] - a; u, d = p @ e, p @ n; m = (u > 0) & (u < L) & (d > -0.12) & (d < 0.95) & (X[:, 2] > 0.05) & (X[:, 2] < H - 0.05); u, d, z = u[m], d[m], X[m, 2]
    nu, nz = max(1, int(L / DU)), max(1, int(H / DZ)); k = np.minimum((z / DZ).astype(int), nz - 1) * nu + np.minimum((u / DU).astype(int), nu - 1); M = np.full(nu * nz, np.nan); o = np.argsort(k); k, d = k[o], d[o]; c, i, q = np.unique(k, return_index=True, return_counts=True)
    for c_, i_, q_ in zip(c, i, q):
        if q_ >= 4: M[c_] = np.median(d[i_:i_ + q_])
    return M.reshape(nz, nu)


def buscar(esc, X, log=lambda s: None):
    """→ [dict(a, e, n, L, fondo, huecos=[(u0, u1, z0, z1)], armarios=[id])]"""
    H, out = float(esc["medidas"]["alto"]), []
    AR = [o for o in esc["objetos"] if o["tipo"] in ("armario", "mueble_bajo", "estanteria") and o["caja"]["z1"] - o["caja"]["z0"] > 0.35]
    for a, e, n, L in lados(esc["paredes"]):
        if L < 1.4: continue
        S = []
        for o in AR:
            b = o["caja"]; f = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); g = np.array([-f[1], f[0]]); c = np.array([b["cx"], b["cy"]]) - a; me = lambda v: abs(v @ f) * b["sx"] / 2 + abs(v @ g) * b["sy"] / 2; u, d = c @ e, c @ n
            if 0 < u < L and -0.1 < d - me(n) < 0.45 and 0.22 < d + me(n) < 0.85: S.append((o, d + me(n), u - me(e), u + me(e)))
        if len(S) < 2 and not any(s[0]["caja"]["z1"] > H - 0.35 and s[3] - s[2] > 0.7 for s in S): continue
        M = mapa(X, a, e, n, L, H); v = np.isfinite(M)
        if v.mean() < 0.35 or not S: continue
        q = M[v & (M > 0.22)]
        if len(q) < 40: continue
        h, b_ = np.histogram(q, np.arange(0.20, 0.90, 0.02)); h = np.convolve(h, np.ones(3), "same"); fo = float(np.median(q[np.abs(q - (b_[h.argmax()] + 0.01)) < 0.035])); P = v & (np.abs(M - fo) < 0.04)
        nz = M.shape[0]; ar = slice(int(0.80 * nz), nz); col = P.any(0); alta = v[ar].any(0); cu = float(P.sum() / v.sum()); al = float((P[ar].any(0) & alta).sum() / max(1, alta.sum())); an = float(np.mean(ndimage.binary_closing(np.pad(col, 4), np.ones(5))[4:-4]))
        cerca = [s for s in S if abs(s[1] - fo) < 0.08]; log(f"  frente a {fo:.2f} m del fondo ({L:.2f} m de largo): lo es el {100 * cu:.0f} % de lo que se ve, el {100 * al:.0f} % por arriba, {len(cerca)} armarios a ras")
        if cu < 0.55 or al < 0.70 or an < 0.75 or not cerca: continue
        F = v & (M < fo - 0.15); F = ndimage.binary_opening(ndimage.binary_closing(np.pad(F, 2), np.ones((3, 3)))[2:-2, 2:-2], np.ones((3, 4))); l, k = ndimage.label(F); HU = []
        for s in ndimage.find_objects(l):
            z0, z1, u0, u1 = s[0].start * DZ, s[0].stop * DZ, s[1].start * DU, s[1].stop * DU
            if u1 - u0 > 0.30 and z1 - z0 > 0.45: HU.append((round(u0, 3), round(u1, 3), round(0.0 if z0 < 0.35 else z0, 3), round(min(z1, H), 3)))
        out.append(dict(a=[float(x) for x in a], e=[float(x) for x in e], n=[float(x) for x in n], L=round(L, 3), fondo=round(fo, 3), huecos=HU, armarios=[s[0]["id"] for s in cerca]))
    return out


def _en(r, p): c = np.array(p, float) - r["a"]; return float(c @ np.array(r["e"])), float(c @ np.array(r["n"]))


def tablero(X, r, h):
    """a qué altura está la tabla que hay dentro del hueco (un tocador, un escritorio): la altura con más puntos entre 45 y 110 cm, fuera del fondo → z o None"""
    p = X[:, :2] - r["a"]; u, d = p @ np.array(r["e"]), p @ np.array(r["n"]); m = (u > h[0] + 0.08) & (u < h[1] - 0.08) & (d > 0.08) & (d < r["fondo"] - 0.04) & (X[:, 2] > 0.45) & (X[:, 2] < 1.10); z = X[m, 2]
    if len(z) < 60: return None
    n, b = np.histogram(z, np.arange(0.45, 1.12, 0.02)); k = int(n.argmax()); return round(float(np.median(z[np.abs(z - b[k] - 0.01) < 0.02])), 3) if n[k] > 0.18 * len(z) else None


def tono_del_marco(c):
    """entre los armarios se cuela la madera de sus cantos: si hay bastante pintura clara, el marco es de ese color; si no, el que más hay"""
    c = np.asarray(c, float); k = (c.max(1) - c.min(1)) < 0.30 * np.maximum(1, c.max(1)); q = c[k & (c.mean(1) > np.percentile(c.mean(1), 40))]; v = np.median(q, 0) if k.mean() > 0.12 and len(q) > 40 else np.median(c, 0)
    v = 0.35 * v + 0.65 * v.max() if k.mean() > 0.12 else v; return [int(x) for x in (np.minimum(250, v * max(1.0, 215 / max(1.0, v.max()))) if k.mean() > 0.12 else v)]      # a la sombra de la habitación, un blanco mide 150


def hasta_el_canto(t, r, O):
    """los altillos llegan hasta donde llega el armario que tienen debajo (43828463: faltaba la hoja de la esquina): se alarga la caja y se añade otra hoja como la de al lado"""
    e = np.array(r["e"]); n = 0
    def tramo(b): f = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); k = "sx" if abs(f @ e) > 0.7 else "sy"; u, _ = _en(r, (b["cx"], b["cy"])); return u - b[k] / 2, u + b[k] / 2, k, (1 if (f if k == "sx" else np.array([-f[1], f[0]])) @ e > 0 else -1)
    for i in r["armarios"]:
        o = O[i]; b = o["caja"]
        if b["z0"] < 1.2 or not o.get("paneles"): continue
        for j in r["armarios"]:
            q = O[j]["caja"]
            if j == i or q["z1"] > b["z0"] + 0.25: continue
            u0, u1, k, sg = tramo(b); v0, v1, *_ = tramo(q)
            if min(u1, v1) - max(u0, v0) < 0.30 * (v1 - v0): continue
            for lado, d in ((1, v1 - u1), (-1, u0 - v0)):
                if not 0.18 < d < 0.75: continue
                L = u1 - u0; P = o["paneles"]; al_final = lado * sg > 0; ve = max(P, key=lambda p: p["u1"]) if al_final else min(P, key=lambda p: p["u0"]); nu = dict(ve); f_ = L / (L + d)
                for p in P: p["u0"], p["u1"] = (p["u0"] * f_, p["u1"] * f_) if al_final else (1 - (1 - p["u0"]) * f_, 1 - (1 - p["u1"]) * f_)
                nu.update(u0=f_ if al_final else 0.0, u1=1.0 if al_final else 1 - f_, bisagra="d" if ve.get("bisagra") == "i" else "i"); ti = [x for x in ve.get("tiradores") or []]
                if ti: nu["tiradores"] = [[round(1 - ti[0][0], 3)] + list(ti[0][1:])]
                P.append(nu); P.sort(key=lambda p: (p["v0"], p["u0"])); b[k] = float(L + d); m = np.array([b["cx"], b["cy"]]) + e * lado * d / 2; b["cx"], b["cy"] = float(m[0]), float(m[1]); o.setdefault("texturas", {}).pop(o.get("frente", "y0"), None); n += 1; t.log(f"{o.get('nombre')}: sigue {100 * d:.0f} cm más, hasta el canto del armario de debajo"); break
    return n


def poner(t, esc, X, rgb=None):
    """→ cuántos frentes. Los armarios, a ras del frente; la mesa del hueco, tabla de lado a lado; el espejo, de pie encima de ella"""
    if not CFG.get("empotrados", True): return 0
    R = buscar(esc, X, t.log)
    for r in R:
        e, n, a = (np.array(r[k]) for k in "ena"); O = {o["id"]: o for o in esc["objetos"]}
        for i in r["armarios"]:
            b = O[i]["caja"]; f = np.array([math.cos(b["yaw"]), math.sin(b["yaw"])]); g = np.array([-f[1], f[0]]); u, d = _en(r, (b["cx"], b["cy"])); k = "sx" if abs(f @ n) > 0.7 else "sy"; at = max(0.0, d - b[k] / 2); s = r["fondo"] + 0.012 - at; b[k] = float(s); c = a + e * u + n * (at + s / 2); b["cx"], b["cy"] = float(c[0]), float(c[1]); O[i]["empotrado"] = True; O[i].pop("base", None)
        hasta_el_canto(t, r, O)
        r["tablas"] = []
        for h in r["huecos"]:
            z = tablero(X, r, h); M = []
            for o in esc["objetos"]:
                if o["tipo"] not in ("mesa", "mesita", "mueble_bajo", "estanteria") or o["id"] in r["armarios"]: continue
                u, d = _en(r, (o["caja"]["cx"], o["caja"]["cy"]))
                if h[0] < u < h[1] and 0 < d < r["fondo"] and max(o["caja"]["sx"], o["caja"]["sy"]) > 0.7 * (h[1] - h[0]): M.append(o)
            if z is None and not M: continue
            if z is None: z = M[0]["caja"]["z1"]
            if M: c = list(M[0].get("color_tablero") or M[0]["color"]); esc["objetos"][:] = [o for o in esc["objetos"] if not any(o is q for q in M)]
            else: c = None
            r["tablas"].append(dict(u0=h[0], u1=h[1], z=float(z), color=c)); t.log(f"  en el hueco, una tabla de lado a lado a {z:.2f} m" + (f" (era {M[0].get('nombre')})" if M else ""))
            for w in esc["paredes"]:                                          # el espejo del fondo, de pie sobre la tabla
                wa = np.array(w["a"][:2], float); we = np.array(w["b"][:2], float) - wa; we = we / max(1e-6, np.hypot(*we))
                for q in (w.get("cuadros") or []) + (w.get("espejos") or []):
                    u, d = _en(r, wa + we * (q["u0"] + q["u1"]) / 2)
                    if h[0] < u < h[1] and abs(d) < 0.12 and 0 < abs(q.get("z0", 9) - z) < 0.30: q["z1"] = round(q["z1"] + z - q["z0"], 3); q["z0"] = round(z, 3)
        if rgb is not None:
            p = X[:, :2] - a; u, d = p @ e, p @ n; m = (np.abs(d - r["fondo"]) < 0.03) & (u > 0) & (u < r["L"]) & (X[:, 2] > 0.1)
            for i in r["armarios"]:
                b = O[i]["caja"]; ui, _ = _en(r, (b["cx"], b["cy"])); l = max(abs(math.cos(b["yaw"]) * e[0] + math.sin(b["yaw"]) * e[1]) * b["sx"], abs(-math.sin(b["yaw"]) * e[0] + math.cos(b["yaw"]) * e[1]) * b["sy"]) / 2 + 0.02; m &= ~((np.abs(u - ui) < l) & (X[:, 2] > b["z0"] - 0.02) & (X[:, 2] < b["z1"] + 0.02))
            c = np.asarray(rgb)[m]
            if len(c) > 80: r["color"] = tono_del_marco(c)
        r["alto"] = float(esc["medidas"]["alto"]); t.log(f"frente de obra: {r['L']:.2f} m de armarios empotrados a {r['fondo']:.2f} m del fondo, con {len(r['huecos'])} hueco(s) " + ", ".join(f"de {h[1] - h[0]:.2f} × {h[3] - h[2]:.2f} m" for h in r["huecos"]) + f", color {r.get('color')}")
    esc["empotrados"] = R; return len(R)
