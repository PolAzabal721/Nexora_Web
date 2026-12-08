# Muebles procedurales de Infinigen 2 (Princeton, licencia BSD) hechos a la MEDIDA del mueble real.
# Se ejecuta con el Python 3.11 + bpy 4.2 de herramientas\infinigen_env (no con el Blender normal).
# Uso: python generador_infinigen.py <pedido.json> <salida.blend>
#   pedido.json: [{"id": 3, "tipo": "sofa", "medidas": [largo, fondo, alto], "semilla": 3}, ...]
import sys, os, json, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "infinigen_src"))
import bpy
import numpy as np
import procfunc as pf


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def realizar(obj, nombre):
    """aplica nodos/subdivisión/desplazamiento para que el Blender normal lo abra como malla fija"""
    ob = obj.item() if hasattr(obj, "item") else obj
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    try: bpy.ops.object.convert(target="MESH")
    except Exception as e: print("convert", e)
    ob = bpy.context.view_layer.objects.active or ob
    ob.name = nombre
    return ob


def hacer(p):
    tipo = p["tipo"]; L, F, A = p["medidas"]; rng = np.random.default_rng(p.get("semilla", 0))
    if tipo in ("sofa", "sillon"):
        from infinigen2.objects import sofa as m
        return m.sofa_rand(rng, dimensions=pf.Vector((F, L, A))).mesh
    if tipo in ("mesa", "mesita"):
        from infinigen2.objects import table as m
        r = m.table_dining_rand(rng, dimensions=(L, F, A))
        return r.mesh if hasattr(r, "mesh") else r[0]
    if tipo == "silla":
        from infinigen2.objects import chair as m
        f = getattr(m, "chair_dining_rand", None) or getattr(m, "chair_rand")
        r = f(rng); return r.mesh if hasattr(r, "mesh") else r
    if tipo == "lampara_techo":
        from infinigen2.objects import ceiling_light as m
        f = [getattr(m, n) for n in dir(m) if n.endswith("_rand")][0]
        r = f(rng); return r.mesh if hasattr(r, "mesh") else r
    raise ValueError("tipo sin generador: " + tipo)


if __name__ == "__main__":
    pedido = json.load(open(sys.argv[1], encoding="utf8")); salida = sys.argv[2]
    limpiar(); hechos = {}
    from infinigen2.exporters.realize_mesh import realize_scene
    for p in pedido:
        try:
            res = hacer(p)
            try: realize_scene()
            except Exception as e: print("realize", e)
            ob = realizar(res, f"ig_{p['id']}")
            hechos[p["id"]] = ob.name; print("OK", p["id"], p["tipo"], tuple(round(v, 2) for v in ob.dimensions))
        except Exception as e:
            import traceback; traceback.print_exc(); print("FALLO", p["id"], p["tipo"], e)
    bpy.ops.wm.save_as_mainfile(filepath=salida)
    json.dump(hechos, open(os.path.splitext(salida)[0] + ".json", "w"))
