# Prueba de la regla «suelo detrás de la pared» (etapa_medidas) en la copia del afinador: cuántos muebles de Apple quedan dentro.
import sys, os, json, glob, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from comun import CFG, Trabajo
R = r"C:\Users\Pol\Videos\pillao-render\banco_pc"
CFG["trabajos"] = os.path.join(R, "trabajos_afinar")
if len(sys.argv) > 2: CFG["paredes_fuera_tipo"] = sys.argv[2]
import etapa_medidas
ult = sorted(glob.glob(os.path.join(R, "resultados", "ronda_pc_*")))[-1]
tot = [0, 0, 0]
for f in sorted(glob.glob(os.path.join(ult, "*.json"))):
    if "_" in os.path.basename(f): continue
    r = json.load(open(f)); vid = r.get("video")
    if not r.get("cajas_apple") or not os.path.isdir(os.path.join(CFG["trabajos"], "arkit-" + vid)): continue
    res = {}
    for fr in (0, float(sys.argv[1])):
        CFG["paredes_suelo_fuera"] = fr
        out = io.StringIO()
        with contextlib.redirect_stdout(out): etapa_medidas.ejecutar(Trabajo("arkit-" + vid))
        res[fr] = (Trabajo("arkit-" + vid).leer("medidas.json")["caja"], [l for l in out.getvalue().splitlines() if "detrás" in l])
    def dentro(B): return sum(B["x0"] - 0.1 <= c["cx"] <= B["x1"] + 0.1 and B["y0"] - 0.1 <= c["cy"] <= B["y1"] + 0.1 for c in r["cajas_apple"])
    a, b = dentro(res[0][0]), dentro(res[float(sys.argv[1])][0]); n = len(r["cajas_apple"])
    tot[0] += a; tot[1] += b; tot[2] += n
    if a != b or res[float(sys.argv[1])][1]: print(vid, "dentro", a, "->", b, "de", n, res[float(sys.argv[1])][1], flush=True)
    CFG["paredes_suelo_fuera"] = 0
    with contextlib.redirect_stdout(io.StringIO()): etapa_medidas.ejecutar(Trabajo("arkit-" + vid))   # dejar la copia como estaba
print("TOTAL dentro", tot[0], "->", tot[1], "de", tot[2])
