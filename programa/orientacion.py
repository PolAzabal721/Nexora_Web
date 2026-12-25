"""(24 dic) Hacia dónde mira cada mueble, preguntándoselo a sus fotos. Hasta ahora se deducía: el armario, de espaldas a la pared más cercana; la silla, mirando a la mesa. Acierta casi siempre, menos con la isla de la
cocina, la silla apartada o el mueble del rincón. «Orient Anything» (Wang y otros, Zhejiang University, 2024; licencia CC-BY 4.0, https://huggingface.co/Viglong/Orient-Anything) mira UN objeto recortado y dice por qué
lado se le está viendo; como se sabe desde dónde se hizo cada foto, sale el rumbo de verdad en la habitación, y se suman las de varias fotos.
Medido con las direcciones de Apple: sillas 81 % solo con las fotos (con el fondo borrado y sin borrar), 90 % mirando a la mesa y 95 % con las dos cosas; armarios 82 % solo con las paredes y 87 % con las dos."""
import math, numpy as np
from comun import CFG

REPO, PESOS, VERSION = "Viglong/Orient-Anything", "cropsmallEx03/dino_weight.pt", "ecfa089828d9fab521d47133bedbdbfdef151cd4"
PASO = 5                                                                      # grados entre rumbo y rumbo
_M = {}
CARAS = {"y0": (0, -1), "y1": (0, 1), "x0": (-1, 0), "x1": (1, 0)}
CON_FONDO = ("armario", "mueble_bajo", "estanteria", "electrodomestico", "cama")      # un armario blanco recortado sobre blanco es una caja y no se sabe de qué lado está; con la cocina alrededor, sí (77 % frente a 31 %)
TIPOS = ("silla", "sillon", "sofa", "armario", "mueble_bajo", "estanteria", "electrodomestico", "cama", "mesita")


def _modelo():
    if _M: return _M["m"], _M["cabeza"]
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import Dinov2Config, Dinov2Model
    s = torch.load(hf_hub_download(REPO, PESOS, revision=VERSION), map_location="cpu", weights_only=True); d = s["dinov2.embeddings.cls_token"].shape[-1]; n = 1 + max(int(k.split(".")[3]) for k in s if k.startswith("dinov2.encoder.layer."))
    m = Dinov2Model(Dinov2Config(hidden_size=d, num_hidden_layers=n, num_attention_heads=d // 64, image_size=518, patch_size=14)); q = {k[7:]: v for k, v in s.items() if k.startswith("dinov2.")}
    if any("q_proj" in k for k in m.state_dict()):                            # las versiones nuevas de transformers llaman a las capas de otra manera
        for a, b in (("attention.attention.query", "attention.q_proj"), ("attention.attention.key", "attention.k_proj"), ("attention.attention.value", "attention.v_proj"), ("attention.output.dense", "attention.o_proj")): q = {k.replace(a, b): v for k, v in q.items()}
    r = m.load_state_dict(q, strict=False)
    if r.missing_keys or r.unexpected_keys: raise RuntimeError(f"orientación: los pesos no casan ({r.missing_keys[:2]} {r.unexpected_keys[:2]})")
    w = {k[13:]: v for k, v in s.items() if k.startswith("down_sampler.")}

    def cabeza(x):
        for k in ("net1", "net2"):
            x = x @ w[k + ".0.weight"].T + w[k + ".0.bias"]; x = (x - w[k + ".1.running_mean"]) / torch.sqrt(w[k + ".1.running_var"] + 1e-5) * w[k + ".1.weight"] + w[k + ".1.bias"]
            if k == "net1": x = torch.relu(x)
        return x
    m.eval(); _M.update(m=m, cabeza=cabeza); return m, cabeza


def _notas(I, lote=16):
    """I: recortes de 224 × 224 → (n, 360) por qué lado se ve (0 = de frente), y si el modelo cree que tiene un lado de delante"""
    import torch
    m, cab = _modelo(); x = torch.from_numpy(((np.array(I, np.float32) / 255 - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)).transpose(0, 3, 1, 2)); S = []
    with torch.no_grad():
        for i in range(0, len(x), lote): S.append(cab(m(pixel_values=x[i:i + lote]).last_hidden_state[:, 0]).float())
    s = torch.cat(S).numpy(); return s[:, :360], 1 / (1 + np.exp(np.clip(s[:, -1] - s[:, -2], -30, 30)))


def suavizar(s, suave=12, mezcla=0.15):
    """lo que da el modelo para cada grado → probabilidad por grado; ± 12° de holgura y un 15 % repartido por si se equivoca del todo"""
    p = np.exp(s - s.max()); p /= p.sum(); x = np.arange(-36, 37); k = np.exp(-0.5 * (x / suave) ** 2); k /= k.sum(); return (1 - mezcla) * np.convolve(np.r_[p[-36:], p, p[:36]], k, "valid") + mezcla / 360


def al_mundo(P, desde):
    """P: (fotos, 360) por qué lado se ve; desde: rumbo del mueble a la cámara en cada foto → cuánto apoyan las fotos cada rumbo del mundo (0 = lo mismo que al azar), cada PASO grados"""
    A = np.radians(np.arange(0, 360, PASO)); return np.mean([[math.log(p[int(round(math.degrees(d - a))) % 360] * 360) for a in A] for p, d in zip(P, desde)], 0)


def apoyo(v, a):
    """cuánto apoyan las fotos que el mueble mire hacia el rumbo a (radianes)"""
    x = (math.degrees(a) % 360) / PASO; i = int(x); f = x - i; n = len(v); return float((1 - f) * v[i % n] + f * v[(i + 1) % n])


def rumbo(v, cerca=None, tope=50):
    """el rumbo más apoyado (radianes) y su apoyo; con «cerca», solo los que se apartan menos de «tope» grados de él"""
    A = np.arange(0, 360, PASO); w = np.asarray(v, float)
    if cerca is not None: w = np.where(np.abs((A - math.degrees(cerca) + 180) % 360 - 180) <= tope, w, -9.0)
    i = int(w.argmax()); return math.radians(A[i]), float(w[i])


# ------------------------------------------------------------------ recortes
def _dentro(c, b, D, u, v, holgura=0.08):
    """de los puntos (u, v) de la foto, los que caen dentro de la caja según a qué distancia está cada uno"""
    e = float(c.d.get("escala", 1.0)); h, w = D.shape; z = D[np.clip((v / c.h * h).astype(int), 0, h - 1), np.clip((u / c.w * w).astype(int), 0, w - 1)]; X = np.stack([(u - c.cx) / c.fx * z, (v - c.cy) / c.fy * z, z], -1) - c.t; X = X @ c.R
    k, s = math.cos(b["yaw"]), math.sin(b["yaw"]); dx, dy = X[..., 0] - b["cx"], X[..., 1] - b["cy"]; return (np.abs(k * dx + s * dy) < b["sx"] / 2 + holgura) & (np.abs(-s * dx + k * dy) < b["sy"] / 2 + holgura) & (X[..., 2] > b["z0"] - 0.02) & (X[..., 2] < b["z1"] + holgura) & (z > 0), z > 0


def silueta(c, b, q, X=None, lado=160):
    """qué parte del recuadro q es el mueble y no lo de detrás o lo de delante → máscara (0-1) o None"""
    from scipy import ndimage
    u0, v0, u1, v1 = q; n = lado / max(u1 - u0, v1 - v0); w, h = max(8, int((u1 - u0) * n)), max(8, int((v1 - v0) * n)); u, v = np.meshgrid(u0 + (np.arange(w) + 0.5) / w * (u1 - u0), v0 + (np.arange(h) + 0.5) / h * (v1 - v0)); D = c.profundidad()
    if D is not None:
        m, hay = _dentro(c, b, D, u, v)
        if hay.mean() > 0.3:
            if not hay.all(): i = ndimage.distance_transform_edt(~hay, return_distances=False, return_indices=True); m = m[tuple(i)]      # donde no se sabe a qué distancia está, como lo de al lado
            return ndimage.binary_opening(m, iterations=1)
    if X is None or len(X) < 40: return None
    a, b_, z = c.proyectar(X); ok = (z > 0) & (a > u0) & (a < u1) & (b_ > v0) & (b_ < v1); m = np.zeros((h, w), bool); m[((b_[ok] - v0) / (v1 - v0) * h).astype(int).clip(0, h - 1), ((a[ok] - u0) / (u1 - u0) * w).astype(int).clip(0, w - 1)] = True      # sin distancias: los puntos del mueble, engordados
    return ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(m, 12), iterations=8))[12:-12, 12:-12] if m.sum() > 25 else None


def recortes(c, b, q, X=None, lado=224, marco=0.85, minimo=0.12):
    """el mueble en la foto c, derecho y en un cuadrado: [con el fondo en blanco, con lo de verdad alrededor]; [] si apenas se ve"""
    from PIL import Image
    import verificador
    m = silueta(c, b, q, X)
    if m is not None and m.mean() < minimo: return []
    k = verificador.giro(c); im = np.rot90(c.imagen(), k); H, W = im.shape[:2]; p = verificador.girar_caja(tuple(q), c.w, c.h, k); cx, cy, L = (p[0] + p[2]) / 2, (p[1] + p[3]) / 2, max(p[2] - p[0], p[3] - p[1]) / marco; f = Image.fromarray(im)
    if L < 24: return []
    foto = np.asarray(f.transform((lado, lado), Image.AFFINE, (L / lado, 0, cx - L / 2, 0, L / lado, cy - L / 2), Image.BILINEAR) if L < 2 * lado else f.crop((int(cx - L / 2), int(cy - L / 2), int(cx + L / 2), int(cy + L / 2))).resize((lado, lado), Image.LANCZOS)); out = [foto]
    if m is not None:
        m = np.rot90(m, k); r = [int(max(0, p[0])), int(max(0, p[1])), int(min(W, p[2])), int(min(H, p[3]))]; a = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((max(1, r[2] - r[0]), max(1, r[3] - r[1])), Image.BILINEAR), np.float32)[..., None] / 255; y, x = np.where(a[..., 0] > 0.5)
        if len(y) > 200:
            s = (slice(y.min(), y.max() + 1), slice(x.min(), x.max() + 1)); t = (im[r[1]:r[3], r[0]:r[2]].astype(np.float32) * a + 255 * (1 - a))[s].astype(np.uint8); h, w = t.shape[:2]; n = int(max(h, w) / marco); T = np.full((n, n, 3), 255, np.uint8); T[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = t; out.append(np.asarray(Image.fromarray(T).resize((lado, lado), Image.LANCZOS)))
    return out


def fotos_de(V, b, n=5):
    """en qué fotos se ve mejor la caja (entera, grande y desde sitios distintos), más de las que hacen falta por si en alguna está tapada"""
    import revisor
    q, den, fr = revisor.recuadros(V, revisor.bx(b)); s = np.where(fr, den, 0) * np.sqrt(np.minimum((q[:, 2:] - q[:, :2]).prod(1) / V.wh.prod(1), 0.35)); s = np.where(den < 0.6, 0.3 * s, s); E = []
    for f in np.argsort(-s):
        if s[f] <= 0.02 or len(E) >= 3 * n: break
        if all(abs(int(f) - e) > 2 for e, _ in E): E.append((int(f), q[f]))
    return E


def poner(t, objs, cams, X=None, IX=None, tipos=TIPOS, n=5):
    """pone en cada mueble o["rumbos"]: cuánto apoyan sus fotos cada rumbo (cada PASO grados), y con cuántas"""
    import revisor
    V = revisor.Vistas(cams); I, de = [], []
    for o in objs:
        if o["tipo"] not in tipos: continue
        b = o.get("caja_vista") or o["caja"]; k = 0; P = X[IX[str(o["id"])]] if X is not None and IX is not None and str(o["id"]) in IX.files else None
        for f, q in fotos_de(V, b, n):
            try: R = recortes(cams[f], b, q, P)
            finally: cams[f].libre()
            if not R: continue
            if o["tipo"] in CON_FONDO: R = R[:1]
            d = np.asarray(cams[f].C)[:2] - [b["cx"], b["cy"]]; [(I.append(r), de.append((o, math.atan2(d[1], d[0])))) for r in R]; k += 1
            if k == n: break
    if not I: return 0
    S, _ = _notas(I); hechos = 0
    for o in objs:
        i = [j for j, (q, _) in enumerate(de) if q is o]
        if i: o["rumbos"] = dict(v=[round(float(x), 3) for x in al_mundo([suavizar(S[j]) for j in i], [de[j][1] for j in i])], n=len({de[j][1] for j in i})); hechos += 1
    return hechos


# ------------------------------------------------------------------ con lo demás que se sabe
PESOS_CARA = {"armario": (0.91, 0.45, 1.10, 0.87, 0.73), "electrodomestico": (1.17, 0.77, 1.03, 0.99, 0.0)}      # fotos, metros de la espalda a la pared, tocarla, sitio libre delante, lado largo (aprendido con 211 armarios y 31 aparatos de Apple)


def cara(b, pared, v, tipo="armario"):
    """la cara de delante de un armario o un aparato: la que dicen a la vez sus fotos y la pared. pared(p) → metros de p a la pared más cercana"""
    w = PESOS_CARA.get(tipo, PESOS_CARA["armario"]); k, s = math.cos(b["yaw"]), math.sin(b["yaw"]); L = {}
    for q, (nx, ny) in CARAS.items():
        P = lambda g: (b["cx"] + g * (k * nx * b["sx"] - s * ny * b["sy"]) / 2, b["cy"] + g * (s * nx * b["sx"] + k * ny * b["sy"]) / 2); de, dl = min(1.0, max(0.0, pared(P(-1)))), max(0.0, pared(P(1))); an, ot = (b["sx"], b["sy"]) if ny else (b["sy"], b["sx"])
        L[q] = w[0] * apoyo(v, b["yaw"] + math.atan2(ny, nx)) - w[1] * de - w[2] * min(de, 0.15) / 0.15 + w[3] * min(dl, 0.6) / 0.6 + w[4] * math.log(max(0.05, an) / max(0.05, ot))
    return max(L, key=L.get), L


def silla(v, mesa=None, peso=0.6, yaw=None):
    """hacia dónde mira una silla (radianes) y cuánto gana a mirar al lado contrario. mesa: rumbo hacia la mesa, si la tiene al lado; yaw: el de su caja (sus cuatro lados)"""
    A = np.radians(np.arange(0, 360, PASO)); w = np.asarray(v, float).copy()
    if mesa is not None: w += peso * np.maximum(0, np.cos(A - mesa))
    if yaw is not None: w += 0.25 * np.cos(4 * (A - yaw))                      # mejor recta con su caja
    i = int(w.argmax()); lejos = np.abs((np.degrees(A - A[i]) + 180) % 360 - 180) > 60; return float(A[i]), float(w[i] - w[lejos].max())


def _borde(m, p):
    """metros de p al borde de la mesa m (dentro, 0) y rumbo de p hacia la mesa, recto con ella"""
    c, s = math.cos(m["yaw"]), math.sin(m["yaw"]); d = np.array([p[0] - m["cx"], p[1] - m["cy"]]); lx, ly = d @ [c, s], d @ [-s, c]; hx, hy = abs(lx) - m["sx"] / 2, abs(ly) - m["sy"] / 2
    f = np.array([c, s]) * math.copysign(1, lx) if hx > hy else np.array([-s, c]) * math.copysign(1, ly); return max(hx, hy, 0.0), math.atan2(-f[1], -f[0])


def sacar(b, mesas, meter=0.12):
    """una silla no puede estar dentro del tablero: sale por el lado más cercano hasta que solo entran unos centímetros"""
    h = max(b["sx"], b["sy"]) / 2
    for q in mesas:
        m = q["caja"]; c, s = math.cos(m["yaw"]), math.sin(m["yaw"]); d = np.array([b["cx"] - m["cx"], b["cy"] - m["cy"]]); lx, ly = float(d @ [c, s]), float(d @ [-s, c]); px, py = m["sx"] / 2 + h - meter - abs(lx), m["sy"] / 2 + h - meter - abs(ly)
        if px <= 0 or py <= 0: continue
        if px < py: lx = math.copysign(m["sx"] / 2 + h - meter, lx if lx else 1.0)
        else: ly = math.copysign(m["sy"] / 2 + h - meter, ly if ly else 1.0)
        b["cx"], b["cy"] = float(m["cx"] + lx * c - ly * s), float(m["cy"] + lx * s + ly * c)


def alto_del_respaldo(X, m, c, n, h):
    """hasta dónde sube el respaldo de una silla metida en la mesa m: los puntos de justo por fuera del canto (n: hacia fuera; c: su centro)"""
    if X is None: return None
    p = np.array([-n[1], n[0]]); d = X[:, :2] - [m["cx"], m["cy"]]; e = 0.5 * (m["sx"] if abs(n @ [math.cos(m["yaw"]), math.sin(m["yaw"])]) > 0.7 else m["sy"]); u, w = d @ n, (X[:, :2] - c) @ p; q = (u > e + 0.005) & (u < e + 0.13) & (np.abs(w) < 0.8 * h) & (X[:, 2] > 0.30) & (X[:, 2] < 1.2)
    if q.sum() < 60: return None
    z = np.sort(X[q, 2]); H_ = np.histogram(z, np.arange(0.30, 1.24, 0.04))[0]; k = np.where(H_ > 0.25 * np.percentile(H_[H_ > 0], 75))[0]; j = 0
    while j + 1 < len(k) and k[j + 1] - k[j] <= 2: j += 1                     # hasta el primer salto: por encima ya es la pared o lo de detrás
    return float(0.30 + 0.04 * (k[j] + 1))


def meter_bien(t, objs, pared, X=None):
    """(25 dic, Pol: «la mesa de la esquina, ¿qué le pasa?») La silla de un pupitre se quedaba dentro de la mesa, con el respaldo atravesando la tapa: solo se arrimaban las sillas de las mesas grandes. Una silla puede estar metida debajo de una mesa, pero con el respaldo fuera y mirándola.
    En qué lado está lo dicen sus fotos, hacia dónde cae su centro y qué lados dan a la pared. pared(p) → metros de p a la pared → cuántas ha tocado"""
    n_ = 0
    for o in objs:
        if o["tipo"] != "silla": continue
        b = o["caja"]; h = max(b["sx"], b["sy"]) / 2; v = (o.get("rumbos") or {}).get("v")
        for q in objs:
            m = q["caja"]
            if q["tipo"] not in ("mesa", "mesita") or not 0.36 < m["z1"] < 1.0 or m["z0"] > 0.4 or min(m["sx"], m["sy"]) < 0.30: continue
            c, s = math.cos(m["yaw"]), math.sin(m["yaw"]); E = (np.array([c, s]), np.array([-s, c])); e = (m["sx"] / 2, m["sy"] / 2); d = np.array([b["cx"] - m["cx"], b["cy"] - m["cy"]]); l = [float(d @ E[0]), float(d @ E[1])]; r = d + 0.85 * h * np.array([-math.sin(b["yaw"]), math.cos(b["yaw"])])
            if abs(r @ E[0]) > e[0] - 0.02 or abs(r @ E[1]) > e[1] - 0.02: continue      # el respaldo ya está por fuera del tablero
            me = None
            for i in (0, 1):
                for sg in (1, -1):
                    n = sg * E[i]; lado = np.clip(l[1 - i], -max(0.0, e[1 - i] - 0.8 * h), max(0.0, e[1 - i] - 0.8 * h)); p = np.array([m["cx"], m["cy"]]) + E[1 - i] * lado; w = sg * l[i] / e[i] + (apoyo(v, math.atan2(-n[1], -n[0])) if v else 0.0) - (3.0 if pared(p + n * (e[i] + 0.25)) < 0.12 else 0.0)
                    if me is None or w > me[0]: me = (w, i, sg, n, p)
            _, i, sg, n, p = me; nino = m["z1"] < 0.68 and b["z1"] - b["z0"] < 0.72
            if nino: al = alto_del_respaldo(X, m, p, n, h); o["talla"] = round(float(np.clip((al if al and 0.42 < al < 0.80 else max(0.5, b["z1"])) / 0.84, 0.55, 0.9)), 3); b["z0"], b["z1"] = 0.0, round(0.84 * o["talla"], 3)      # en una mesa tan baja se sienta un niño
            cabe = 0.47 * o.get("talla", 1.0) < m["z1"] - 0.10; f = max(sg * l[i], e[i] - h + 0.07) if cabe else e[i] + h - 0.05; a = (b["cx"], b["cy"]); b["cx"], b["cy"] = (float(k) for k in p + n * f); b["yaw"] = float(math.atan2(-n[0], n[1])); n_ += 1
            t.log(f"{o.get('nombre')}: su respaldo atravesaba {q.get('nombre')}: de ({a[0]:.2f}, {a[1]:.2f}) a ({b['cx']:.2f}, {b['cy']:.2f}), mirando a la mesa" + (f"; es de niño, {b['z1']:.2f} m de alto" if nino else "")); break
    return n_


def sillas_de_verdad(t, objs, mesas, lejos=0.25, claro=0.25):
    """Las sillas de una mesa se ordenan a su alrededor, todas iguales y mirándola (Pol, 11 dic). Eso está bien mientras de verdad estén así: la que está apartada, de lado o en otro sitio se deja donde y como se vio.
    Para moverla hace falta haberla medido bien en tres fotos o más; para girarla, que las fotos lo digan claro"""
    movidas = giradas = 0
    for o in objs:
        if o["tipo"] != "silla": continue
        b, a, v = o["caja"], o.get("caja_vista") or o["caja"], (o.get("rumbos") or {}).get("v"); h = min(((*_borde(m["caja"], (a["cx"], a["cy"])), m) for m in mesas), key=lambda q: q[0], default=None); junto = h is not None and h[0] < 1.0
        if (o.get("levantado") or 0) >= 3 and o.get("levantado_acuerdo", 0) >= 0.5 and math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"]) > lejos: b["cx"], b["cy"] = a["cx"], a["cy"]; sacar(b, mesas); movidas += 1
        if not v: continue
        r, m = silla(v, h[1] if junto else None, yaw=a["yaw"]); ahora = b["yaw"] - math.pi / 2; d = abs((r - ahora + math.pi) % (2 * math.pi) - math.pi)
        if d > math.radians(50) and m > (claro if junto else 0.1) or not junto and m > 0.1: b["yaw"] = float((r + math.pi / 2 + math.pi) % (2 * math.pi) - math.pi); giradas += d > math.radians(50)      # (+y de la silla = su respaldo)
    if movidas or giradas: t.log(f"sillas: {movidas} en su sitio de verdad, {giradas} giradas por sus fotos")
    return movidas, giradas
