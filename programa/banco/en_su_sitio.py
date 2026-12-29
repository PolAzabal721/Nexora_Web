# blender -b escena.blend -P en_su_sitio.py -- rayos.npz salida.json   (29 dic) ¿está cada cosa donde la vio la cámara? Se lanzan por la escena dibujada las mismas líneas de vista de las fotos y se compara a qué distancia topan
# → bien: parte de las líneas que topan donde deben (15-18 cm); tapan: lo dibujado que se pone delante de lo que se veía; faltan: dónde había algo que no está dibujado
import bpy, sys, json
import numpy as np
from mathutils import Vector
from collections import defaultdict
en, sa = sys.argv[sys.argv.index("--") + 1:][:2]; z = np.load(en); C, P, N = z["C"], z["P"], z["N"]; dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; A = defaultdict(lambda: [0, 0, set(), []]); falta = []; bien = 0
for c, p, n in zip(C, P, N):
    d = p - c; L = float(np.linalg.norm(d)); o = Vector(c); hit, loc, _, _, ob, _ = sc.ray_cast(dg, o, Vector(d / L)); r = (loc - o).length if hit else 99.0; h = max(0.18, 0.10 * L)
    if hit: a = A[ob.name.split(".")[0]]; a[0] += 1
    if r < L - h: a[1] += 1; a[2].add(int(n)); a[3].append(L - r)
    elif r < L + h: bien += 1
    else: falta.append(p)
T = max(1, len(N)); F = []
if falta: u, ct = np.unique(np.round(np.array(falta) / 0.4).astype(int), axis=0, return_counts=True); F = [dict(donde=[round(float(x) * 0.4, 1) for x in u[i]], lineas=int(ct[i])) for i in np.argsort(-ct)[:10] if ct[i] > 0.002 * T]
json.dump(dict(bien=round(100 * bien / T, 1), tapado=round(100 * sum(a[1] for a in A.values()) / T, 1), falta=round(100 * len(falta) / T, 1), tapan=[dict(que=k, lineas=a[1], de=a[0], fotos=len(a[2]), metros=round(float(np.median(a[3])), 2)) for k, a in sorted(A.items(), key=lambda x: -x[1][1])[:14] if a[1] > 0.003 * T], faltan=F), open(sa, "w"), ensure_ascii=False)
