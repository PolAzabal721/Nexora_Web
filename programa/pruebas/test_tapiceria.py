# (31 dic) de qué va forrado cada asiento y qué costuras lleva, y que Blender las dibuje
import os, sys, json, shutil, subprocess
import pytest
AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, AQUI)
import tapiceria as ta


def _n(**v):
    """notas fijas: lo que no se diga, repartido"""
    def f(Q): r = {k: v.get(k, 0.0) for k in Q}; f_ = max(0.0, 1 - sum(r.values())); q = [k for k in Q if k not in v]; return {k: r[k] + (f_ / len(q) if k in q else 0) for k in Q}
    return f


def test_terciopelo_con_botones():
    r = ta.decidir(False, _n(forrado=0.9, terciopelo=0.8, botones=0.9, respaldo=0.8, asiento=0.2)); assert r["que"] == "terciopelo" and r["botones"] == "respaldo" and not r["rombos"]


def test_una_bolsa_de_lunares_no_son_botones():
    n = _n(forrado=0.9, lisa=0.7); assert not ta.decidir(False, lambda Q: {"botones": 0.88, "sin": 0.12} if Q is ta.BOTONES else dict({k: 0.1 for k in Q}, liso=0.5, botones=0.36, rombos=0.04) if Q is ta.COSIDO else n(Q)).get("botones")


def test_cuero_con_canales_o_pespunte():
    assert ta.decidir(True, _n(cuero=0.9, canales=0.75, tumbados=0.9, botones=0.05))["canales"] == "tumbados"
    assert ta.decidir(True, _n(cuero=0.9, pespunte=0.8, canales=0.1, botones=0.02)).get("pespunte")


def test_la_de_plastico_no_va_forrada():
    assert ta.decidir(False, _n(plastico=0.94, forrado=0.03)) is None


def test_un_sofa_con_mantas_siempre_va_forrado():
    assert ta.decidir(False, _n(plastico=0.5, forrado=0.1, lisa=0.9), silla=False)["que"] == "lisa"


def test_las_sillas_iguales_llevan_la_misma():
    O = [dict(id=i, tipo="silla", estilo="alta", nombre=f"silla {i}", material="piel", caja={}) for i in range(4)] + [dict(id=9, tipo="mesa", nombre="mesa", caja={})]
    t = type("T", (), {"log": lambda s, m: None})(); assert ta.poner(t, O, [], None, recortes=lambda o: [o["id"]], notas=lambda F, Q: _n(cuero=0.9, pespunte=0.8, canales=0.1, botones=0.02)(Q)) == 4
    assert all(o["tapiceria"]["que"] == "cuero" for o in O[:4]) and "tapiceria" not in O[4]


BL = os.environ.get("BLENDER") or shutil.which("blender") or next((p for p in ("/home/claude/w/blender-5.3.1-linux-x64/blender",) if os.path.exists(p)), None)
GUION = """
import sys, json, os, bpy
P, D = sys.argv[sys.argv.index("--") + 1:][:2]
s = open(P + "/constructor_blender.py", encoding="utf8").read(); i = s.index('exec(open(os.path.join(AQUI_PROG, "modelos_grandes.py")'); i = s.index("\\n", i); __file__ = P + "/constructor_blender.py"; sys.argv = ["b", "--", D, "solo_escena"]; exec(compile(s[:i], "c", "exec"))
def alto(I_, q, tipo, es, **k):
    o = dict(id=I_, tipo=tipo, nombre="x", color=[90, 60, 50], caja=dict(cx=0, cy=0, sx=1.8, sy=.9, yaw=0, z0=0, z1=.85), **k); o["estilo" if tipo == "silla" else "sofa_estilo"] = es
    if q: o["tapiceria"] = q
    ex, ey = (.9, .45) if tipo != "silla" else (.23, .26); return (silla_segun if tipo == "silla" else sofa_segun)(o, ex, ey, 0, .85)
R = {}
for I_, (n, q, tipo, es) in enumerate((("botones", dict(que="terciopelo", botones="respaldo"), "sofa", "recto"), ("asiento", dict(que="lisa", botones="asiento"), "sofa", "recto"), ("canales", dict(que="cuero", canales="tumbados"), "silla", "patin"), ("nada", None, "sofa", "recto"))):
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
    P_ = alto(I_, q, tipo, es, material="piel" if q and q["que"] == "cuero" else None); bpy.context.view_layer.update(); B = [p for p in P_ if "_botones" in p.name]; R[n] = dict(botones=len(B), z=[max((b.matrix_world @ v.co).z for v in b.data.vertices) for b in B], tapiz=[m.get("tapiz") for p in P_ if p.type == "MESH" for m in p.data.materials if m.get("tapiz")][:1], costura=any("cost" in p.data.attributes for p in P_ if p.type == "MESH"), puntos=max(len(p.data.vertices) for p in P_ if p.type == "MESH" and ("_asiento" in p.name)))
open(D + "/r.json", "w").write(json.dumps(R))
"""


@pytest.mark.skipif(not BL, reason="sin Blender")
def test_se_dibuja(tmp_path):
    os.makedirs(tmp_path / "texturas"); base = json.load(open(os.path.join(AQUI, "pruebas", "escena_minima.json"))) if os.path.exists(os.path.join(AQUI, "pruebas", "escena_minima.json")) else dict(medidas=dict(caja=dict(x0=0, x1=4, y0=0, y1=4), alto=2.5), paredes=[], suelo={}, techo={}, objetos=[], puntos=[], render={})
    json.dump(base, open(tmp_path / "escena.json", "w")); (tmp_path / "g.py").write_text(GUION); r = subprocess.run([BL, "-b", "-P", str(tmp_path / "g.py"), "--", AQUI, str(tmp_path)], capture_output=True, text=True, timeout=600)
    assert (tmp_path / "r.json").exists(), r.stdout[-1500:] + r.stderr[-1500:]
    R = json.load(open(tmp_path / "r.json"))
    assert R["botones"]["botones"] == 1 and R["botones"]["z"][0] > 0.6 and R["botones"]["tapiz"] == ["terciopelo"]      # arriba, en el respaldo
    assert R["asiento"]["botones"] == 1 and R["asiento"]["z"][0] < 0.6
    assert R["canales"]["tapiz"] == ["cuero"] and R["canales"]["costura"] and R["canales"]["puntos"] > 3000
    assert R["nada"]["botones"] == 0 and R["nada"]["tapiz"] == []
