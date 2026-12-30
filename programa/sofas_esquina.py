"""(30 dic) Un sofá de esquina se reconoce como dos sofás en ángulo, cada uno con sus dos brazos: en el rincón salían dos brazos chocando y un hueco. Aquí se unen: la pieza larga llega hasta el rincón, con respaldo también en la punta,
y la otra se le pega por delante, sin brazo. En las casas de prueba, los de esquina dan 0,42, 0,56 y 0,64 en la pregunta; dos sofás sueltos en ángulo, 0,07 y 0,00"""
import math
import numpy as np

QUE = {"esquina": ["a corner sectional sofa", "an L-shaped corner couch"], "dos": ["two separate sofas", "a sofa and an armchair next to each other", "two couches placed at a right angle"]}


def _marco(o):
    """centro, a lo largo, hacia atrás, medio largo, medio fondo"""
    b = o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); e = np.array([c, s]); a = np.array([-s, c]) * (1 if o.get("respaldo", 1) > 0 else -1); return np.array([b["cx"], b["cy"]]), e, a, b["sx"] / 2, b["sy"] / 2


def en_angulo(p, q):
    """¿p y q hacen esquina, con los respaldos por fuera? → True/False"""
    for o in (p, q):
        if o["tipo"] not in ("sofa", "sillon") or o.get("partes") or o.get("chaise") or o.get("sin_respaldo") or o.get("sofa_estilo") == "chester" or o["caja"]["sx"] < 1.1 or o["caja"]["z0"] > 0.3: return False
    cp, ep, ap, lp, fp = _marco(p); cq, eq, aq, lq, fq = _marco(q)
    if abs(ap @ aq) > 0.17 or abs(p["caja"]["z1"] - q["caja"]["z1"]) > 0.15: return False
    k = lambda o: np.array(o["color"][:3], float) / max(1.0, sum(o["color"][:3]))
    if np.abs(k(p) - k(q)).max() > 0.04 or not 0.6 < sum(p["color"][:3]) / max(1, sum(q["color"][:3])) < 1.67: return False
    # el rincón: el extremo de p que mira hacia la trasera de q cae cerca de esa trasera, y al revés; y ninguno de los dos pasa por delante del otro
    dq = (cq - cp) @ aq + fq - lp; dp = (cp - cq) @ ap + fp - lq; return bool(abs(dq) < 1.25 and abs(dp) < 1.25 and min(abs(dq), abs(dp)) < 0.45 and (cq - cp) @ aq > 0.2 and (cp - cq) @ ap > 0.2)


def _mover(o, a, b, e, falta):
    """deja la pieza entre a y b, medidos a lo largo de e desde su centro; los cojines se quedan donde estaban"""
    m = (a + b) / 2; c = o["caja"]; c["cx"], c["cy"] = float(c["cx"] + e[0] * m), float(c["cy"] + e[1] * m); c["sx"] = float(b - a); d = o.get("sofa") or {}
    if abs(b - a - falta) > 0.12: o["sofa"] = {k: v for k, v in d.items() if k not in ("juntas", "plazas")}
    for q in o.get("cojines") or []:
        if "u" in q: q["u"] = float(np.clip(q["u"] - m, a - m + 0.3, b - m - 0.3))


def unir(p, q):
    """p, la que llega al rincón (la más larga); q, la que se le pega"""
    if q["caja"]["sx"] > p["caja"]["sx"]: p, q = q, p
    cp, ep, ap, lp, fp = _marco(p); cq, eq, aq, lq, fq = _marco(q); sp = 1 if ep @ aq > 0 else -1; sq = 1 if eq @ ap > 0 else -1
    fondo_q = float((cq - cp) @ ep * sp) + fq                                 # la trasera de q, medida a lo largo de p desde el centro de p
    a, b = sorted((-sp * lp, sp * max(fondo_q, lp - 0.35))); L0 = 2 * lp; _mover(p, a, b, ep, L0)
    frente_p = float((cp - cq) @ eq * sq) - fp                                # el frente de p, a lo largo de q desde el centro de q
    a, b = sorted((-sq * lq, sq * frente_p))
    if b - a > 0.55: _mover(q, a, b, eq, 2 * lq)
    p["esquina"] = sp; q["sin_brazo"] = sq; z = float(np.mean([p["caja"]["z1"], q["caja"]["z1"]]))
    es = next((o["sofa_estilo"] for o in (p, q) if o.get("sofa_estilo") not in (None, "madera", "sin")), "recto"); pa = p.get("sofa_patas") or q.get("sofa_patas") or "tacos"      # (uno solo de esquina no lleva reposabrazos de madera)
    for o in (p, q): o["caja"]["z1"] = z; o["sofa_estilo"] = es; o["sofa_patas"] = pa
    q["color"] = list(p["color"])
    for k in ("tela", "material", "brillo", "colores"):
        if k in p: q[k] = p[k]
        else: q.pop(k, None)
    d, h = p.setdefault("sofa", {}), q.setdefault("sofa", {})
    for k in ("z_faldon", "z_asiento", "alto_asiento", "alto_brazo", "brazo"):
        if k in d: h[k] = d[k]
        elif k in h: d[k] = h[k]
    return p, q


def poner(t, objs, cams, X, notas=None):
    """→ cuántos sofás de esquina"""
    n = 0; S = [o for o in objs if o["tipo"] in ("sofa", "sillon")]
    for i, p in enumerate(S):
        for q in S[i + 1:]:
            if p.get("esquina") or q.get("esquina") or p.get("sin_brazo") or q.get("sin_brazo") or not en_angulo(p, q): continue
            if notas is None:
                import plantas, verificador
                P = []
                for o in (p, q):
                    b = o.get("caja_vista") or o["caja"]; c, s = math.cos(b["yaw"]), math.sin(b["yaw"]); P += [(b["cx"] + c * x - s * y, b["cy"] + s * x + c * y) for x in (-b["sx"] / 2, b["sx"] / 2) for y in (-b["sy"] / 2, b["sy"] / 2)]
                P = np.array(P); lo, hi = P.min(0), P.max(0); F = [f[0] for f in verificador.recortes(cams, dict(p, caja=dict(cx=float(lo[0] + hi[0]) / 2, cy=float(lo[1] + hi[1]) / 2, sx=float(hi[0] - lo[0]), sy=float(hi[1] - lo[1]), yaw=0.0, z0=0.0, z1=0.9)), X, n=4)]
                v = plantas._notas(verificador._siglip(), F, QUE)["esquina"] if F else 0.0
            else: v = notas(p, q)
            t.log(f"{p.get('nombre')} y {q.get('nombre')}: en ángulo, ¿un sofá de esquina? {v:.2f}")
            if v < 0.35: continue
            unir(p, q); n += 1
    return n
