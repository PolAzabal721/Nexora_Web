import sys,glob,re,os; sys.path[:0]=["/home/claude/polazabal721/sv/programa","/home/claude/polazabal721/sv/programa/banco"]
import parecido
from PIL import Image
h=sys.argv[1]; F=[]
for a in sorted(glob.glob(f"sue/{h}A/m_*.jpg")):
    n=int(re.findall(r"m_(\d+)",a)[0]); f=Image.open(f"trabajos/arkit-{h}/fotos/v00/v00_{n:04d}.jpg").convert("RGB"); A,B=Image.open(a),Image.open(a.replace("A/","B/")); print(h,n,round(parecido.nota(f,A)[0],1),"→",round(parecido.nota(f,B)[0],1)); w=520; F.append([x.convert("RGB").resize((w,int(w*x.height/x.width))) for x in (f,A,B)])
H=max(x.height for r in F for x in r); S=Image.new("RGB",(1560,H*len(F))); [S.paste(x,(520*j,H*i)) for i,r in enumerate(F) for j,x in enumerate(r)]; S.save(f"az_{h}.jpg")
