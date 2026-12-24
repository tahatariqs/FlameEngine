"""Writes effect.json files in the project's own readable style."""
import json
from pathlib import Path
ROOT=Path('/home/user/FlameEngine/examples/showcase/effects')
def fmt(x,ind=0,w=170):
    one=json.dumps(x,ensure_ascii=False)
    if len(one)+ind<=w and not (isinstance(x,dict) and ind<=2): return one
    pad=' '*(ind+2)
    if isinstance(x,dict): return '{\n'+',\n'.join(f'{pad}{json.dumps(k)}: {fmt(v,ind+2,w)}' for k,v in x.items())+'\n'+' '*ind+'}'
    if isinstance(x,list): return '[\n'+',\n'.join(pad+fmt(v,ind+2,w) for v in x)+'\n'+' '*ind+']'
    return one
def save(e):
    d=ROOT/e['id']; d.mkdir(exist_ok=True); (d/'effect.json').write_text(fmt(e)+'\n')
def clip(c):
    (ROOT.parent/'clips'/f"{c['id']}.json").write_text(fmt(c)+'\n')
import re
def start(m,**k):
    g=re.match(r'([a-z][\w-]*)([+-][\d.]+)?$',m); o={"startMarker":g[1]}
    if g[2]: o["offsetSeconds"]=float(g[2])
    return o
def end(m):
    g=re.match(r'([a-z][\w-]*)([+-][\d.]+)?$',m); o={"endMarker":g[1]}
    if g[2]: o["endOffsetSeconds"]=float(g[2])
    return o
class Fx:
    def __init__(s,**k): s.e={"schemaVersion":2,**k,"layers":[]}
    def add(s,id,kind,binding,at,dur=None,**k):
        r={"id":id,"kind":kind}
        if binding: r["binding"]=binding
        r|=start(at)
        if isinstance(dur,str): r|=end(dur)
        elif dur is not None: r["durationSeconds"]=dur
        if kind in ('debris','orbit') and 'asset' in k: k['keepShape']=True
        s.e["layers"].append(r|k); return r
    def glow(s,id,b,at,dur,size,op,color,br=1.5,asset="glow",**k): return s.add(id,"card",b,at,dur,asset=asset,faceCamera=True,size=size,opacity=op,color=color,brightness=br,**k)
    def light(s,id,b,at,dur,br,rng,color,**k): return s.add(id,"light",b,at,dur,brightness=br,range=min(60,rng),color=color,**k)
    def sparks(s,id,b,at,n,life,speed,size,color,br=3,asset="glow",spread=(180,180),**k):
        d={"asset":asset,"count":n,"lifetimeSeconds":life,"speed":speed,"spreadDegrees":list(spread),"drag":1.6,"acceleration":[0,-3,0],"size":size,"opacity":[[0,1],[.65,.85],[1,0]],"color":color,"lightEmission":1,"lightInfluence":0,"brightness":br}
        return s.add(id,"burst",b,at,None,**(d|k))
    def stream(s,id,b,at,dur,rate,life,speed,size,color,br=2.5,asset="glow",spread=(180,180),**k):
        d={"asset":asset,"rate":rate,"lifetimeSeconds":life,"speed":speed,"spreadDegrees":list(spread),"size":size,"opacity":[[0,0],[.2,1],[.7,.8],[1,0]],"color":color,"lightEmission":1,"lightInfluence":0,"brightness":br}
        return s.add(id,"stream",b,at,dur,**(d|k))
    def rays(s,id,b,at,n,life,speed,size,color,br=3,spread=(180,180),squash=2.6,**k): return s.sparks(id,b,at,n,life,speed,size,color,br,"streak",spread,**({"squash":squash,"orientation":"VelocityParallel","drag":3.0,"acceleration":[0,0,0]}|k))
    def smoke(s,id,b,at,n,life,speed,size,color,br,op,asset,emit=.3,**k):
        d={"asset":asset,"count":n,"lifetimeSeconds":life,"speed":speed,"spreadDegrees":[70,60],"drag":1.5,"acceleration":[0,2,0],"size":size,"opacity":op,"color":color,"rotationDegrees":[-40,40],"rotationSpeed":[-12,12],"lightEmission":emit,"lightInfluence":0,"brightness":br}
        return s.add(id,"burst",b,at,None,**(d|k))
    def save(s): save(s.e)
SMOKE={"grid":8,"insetPx":8,"lifetimeSeconds":2.2,"frames":70,"gridResolution":80,"vorticity":0.9,"launch":5.0,"heat":2.4,"dissolveFrames":80,"samples":20,"timeoutSeconds":1800,"seed":8134}
def plume(id,grade,**k): return {"id":id,"recipe":"smoke-burst","resolution":2048,"params":{**SMOKE,"grade":grade,**k},"quality":{"low":{"resolution":1024},"emergency":{"static":True}}}
def tex(id,recipe,res=512,low=None,**p): return {"id":id,"recipe":recipe,"resolution":res,**({"params":p} if p else {}),**({"quality":{"low":{"resolution":low or max(64,res//2)}}} if res>=512 else {})}
def mesh(id,recipe,**p): return {"id":id,"recipe":recipe,**({"params":p} if p else {})}
def bind(id,kind,label,**k): return {"id":id,"kind":kind,**k,"label":label}
K=lambda t,l,q,**k:{"t":t,"label":l,**k,"pose":q}
def legs(a=10,b=-10,k=-10,o=7): return {"LeftHip":[a,6,-o],"LeftKnee":[k,0,0],"RightHip":[b,-6,o],"RightKnee":[k,0,0]}
def body(pitch=0,yaw=0,roll=0,down=.08,fwd=0,wp=0,wy=0,np=0,ny=0,up=None): return {"Root":{"rot":[pitch,yaw,roll],"move":[0,-down if up is None else up,fwd]},"Waist":[wp,wy,0],"Neck":[np,ny,0]}
def arms(l,le,r,re): return {"LeftShoulder":l,"LeftElbow":[le,0,0],"RightShoulder":r,"RightElbow":[re,0,0]}
BASE=[tex("glow","radial-glow",128),tex("glint","ember-fleck",256),tex("streak","tapered-streak",128)]
