"""Diagnostic (SPEC_ETAPE2 v16) : classe les 14 tuiles de `docs/essais/builds/verites_sjw_skills.json` par une méthode de comparaison (rang de la vraie compétence parmi les candidats de même élément).
Usage : `python3 pipeline/diag_sjw_skills.py` depuis la racine du dépôt. Méthode « composantes+bbox » (7/14 en tête, dont 6 QTE) ; critère d'adoption : >= 80 %, les 3 « forte », zéro fausse."""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sys, json; sys.path.insert(0,"pipeline")
import builds, icones, numpy as np, cv2
from PIL import Image
cfg=builds.charger_config(); banque=icones.Banque(builds.RACINE)
V=json.load(open("docs/essais/builds/verites_sjw_skills.json"))["tuiles"]
els=banque.elements("sjw_skills"); mq=cfg["masques"]["sjw_skills"]
def tiles():
    for t in V:
        im=Image.open(t["image"]).convert("RGB"); z=cfg["zones"][t["mode"]]["competences"]["sjw"]["skills"][t["slot"]]
        yield t, icones.recadrer(im,z)
def bbox(g):
    ys,xs=np.where(g>0)
    return None if len(ys)<10 else g[ys.min():ys.max()+1,xs.min():xs.max()+1]
def evaluer(score, nom):
    ok=0; out=[]
    for t,rec in tiles():
        e=icones.element_pastille(rec); q=t["slot"].startswith("qte")
        cands=[k for k in banque.categorie("sjw_skills") if (not e or els[k]==e) and (k.startswith("qte")==q)]
        res=sorted(((score(rec,k),k) for k in cands),reverse=True)
        res=[(s,k) for s,k in res if s is not None]
        rang=[k for s,k in res].index(t["id"])+1 if t["id"] in [k for s,k in res] else None
        out.append((t["slot"],t["id"][:28],rang,len(res),round(res[0][0],3) if res else None, res[0][1][:24] if res else None))
    print(nom, "top1:",sum(1 for o in out if o[2]==1),"/",len(out),"top3:",sum(1 for o in out if o[2] and o[2]<=3))
    for o in out: print("  ",o)
N=32
def prep(g, tile):
    g=(g>0).astype(np.uint8)
    if tile:
        # ne garde que les composantes assez grandes, proches du centre
        n,lab,st,cen=cv2.connectedComponentsWithStats(g,connectivity=8)
        keep=np.zeros_like(g); H,W=g.shape
        for i in range(1,n):
            x,y,w,h,a=st[i]
            if a>=0.012*H*W and 0.1*W<cen[i][0]<0.9*W: keep[lab==i]=1
        g=keep
    ys,xs=np.where(g>0)
    if len(ys)<12: return None
    c=g[ys.min():ys.max()+1,xs.min():xs.max()+1].astype(np.float32)
    h,w=c.shape; s=N/max(h,w); c=cv2.resize(c,(max(1,round(w*s)),max(1,round(h*s))),interpolation=cv2.INTER_AREA)
    o=np.zeros((N,N),np.float32); y=(N-c.shape[0])//2; x=(N-c.shape[1])//2; o[y:y+c.shape[0],x:x+c.shape[1]]=c
    return cv2.GaussianBlur(o,(0,0),1.5)
def corr(a,b):
    a=a-a.mean(); b=b-b.mean(); d=np.sqrt((a*a).sum()*(b*b).sum()); return float((a*b).sum()/d) if d else None
cache={}
def sc(rec,k):
    bgr=cv2.cvtColor(np.asarray(rec),cv2.COLOR_RGB2BGR)
    gt=prep(icones._glyphe(bgr,mq,200),True)
    gb=cache.get(k)
    if gb is None: gb=cache[k]=prep(icones._glyphe(banque.categorie("sjw_skills")[k],mq,200),False)
    return None if gt is None or gb is None else corr(gt,gb)
evaluer(sc,"composantes+bbox")
