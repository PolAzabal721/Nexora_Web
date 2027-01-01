# baja y abre los dibujos cifrados de una pasada de GitHub → dib/<casa>/
import subprocess,json,os,sys,zipfile,io
for R in sys.argv[1:]:
    A=json.loads(subprocess.run(["gh","api","--paginate",f"repos/PolAzabal721/nexora_web/actions/runs/{R}/artifacts?per_page=100","--jq","[.artifacts[]|{name,id}]"],capture_output=True,text=True).stdout.replace("]\n[",",").replace("][",",") or "[]")
    for a in A:
        v=a["name"].split("-")[-1]; d=f"{os.environ.get('DEST','dib')}/{v}"
        if os.path.exists(f"{d}/informe.json"): continue
        os.makedirs(d,exist_ok=True); z=subprocess.run(["gh","api",f"repos/PolAzabal721/nexora_web/actions/artifacts/{a['id']}/zip"],capture_output=True).stdout
        with zipfile.ZipFile(io.BytesIO(z)) as f: f.extractall(d)
        subprocess.run(["openssl","pkeyutl","-decrypt","-inkey","clave/privada.pem","-in",f"{d}/{v}.clave","-out",f"{d}/k"],check=True); subprocess.run(["openssl","enc","-d","-aes-256-cbc","-pbkdf2","-in",f"{d}/{v}.cifrado","-out",f"{d}/z.zip","-pass",f"file:{d}/k"],check=True)
        with zipfile.ZipFile(f"{d}/z.zip") as f: f.extractall(d)
        for q in ("k","z.zip",f"{v}.cifrado",f"{v}.clave"): os.remove(f"{d}/{q}")
        i=json.load(open(f"{d}/informe.json")); print(v,"nota",i.get("nota"),i.get("minutos"),"min",i.get("tiempos"),"ERROR "+i["error"][-600:] if i.get("error") else "bien")
