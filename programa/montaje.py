import json, sys
from PIL import Image, ImageDraw
O=json.load(open('objetos.json'))
W=8; s=Image.new('RGB',(W*200,max(1,(len(O)+W-1)//W)*230),'white')
for i,o in enumerate(O):
    try: im=Image.open('recortes/obj%02d.jpg'%o['id']).convert('RGB'); im.thumbnail((200,200))
    except: continue
    x,y=(i%W)*200,(i//W)*230; s.paste(im,(x,y)); b=o['caja']
    ImageDraw.Draw(s).text((x+2,y+202),"%d %s %.2fx%.2fx%.2f"%(o['id'],o['tipo'],b['sx'],b['sy'],b['z1']-b['z0']),fill=(200,0,0))
s.save(sys.argv[1],quality=85)
