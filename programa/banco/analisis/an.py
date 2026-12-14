import json,sys,collections
d=json.load(open(sys.argv[1])); lista=json.load(open('lista.json'))
ids=[x['video_id'] for x in lista]; g1=set(ids[:16])
C=d['casas']; n=len(d['combinaciones'])
def med(i,S): v=[c['notas'][i] for k,c in C.items() if k in S and c.get('notas') and c['notas'][i] is not None]; return sum(v)/len(v)
A=g1; B=set(ids[16:])
for i,cb in enumerate(d['combinaciones']):
    up=[k for k,c in C.items() if c.get('notas') and c['notas'][i] is not None and c['notas'][i]>c['notas'][0]+1e-9]
    dn=[k for k,c in C.items() if c.get('notas') and c['notas'][i] is not None and c['notas'][i]<c['notas'][0]-1e-9]
    print(json.dumps(cb), 'todas %.2f'%med(i,set(ids)), 'g1 %.2f g2 %.2f'%(med(i,A),med(i,B)), 'suben',len(up),'bajan',len(dn))
