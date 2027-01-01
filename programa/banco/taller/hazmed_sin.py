import sys; P="/home/claude/polazabal721/sv/programa"; sys.path[:0]=[P,P+"/banco"]
from comun import CFG,Trabajo; import desde_arkit,etapa_medidas
desde_arkit.tramo_bueno=lambda traj,**k:(-1e18,1e18,0); v=sys.argv[1]; CFG.update(recortes=True); desde_arkit.main(f"/home/claude/w/arkit/{v}",f"arkit-{v}"); etapa_medidas.ejecutar(Trabajo(f"arkit-{v}")); print("HECHO")
