from lib import *
import sys
# One broad crumpled sheet. Rows run from the near lip (v=0) to the far crest (v=1); 7 points along each.
def rows(*r): return [[list(p) for p in x] for x in r]
# rows make a trough: near lip in front of the figure, cloth under it, a wall and crest behind it
curl=rows([[-13.5,3.4,2.6],[-9,2.6,4.6],[-4.2,3.4,5.6],[1,2.3,5.9],[6,3.4,5.4],[10.6,2.8,3.9],[14.6,4.6,1.4]],
 [[-14,3.0,-.4],[-9.4,1.4,1.2],[-4.4,.8,1.8],[1,.6,2.0],[6.4,.8,1.8],[11,1.8,.6],[15.2,4.0,-1]],
 [[-13.8,6.4,-4.6],[-9.4,5.2,-4.8],[-4.4,3.2,-5.4],[1,3.8,-5.8],[6.6,3.2,-5.4],[11.2,5.6,-5],[15,7.2,-5]],
 [[-12.8,10.4,-6.6],[-8.6,11.6,-7.4],[-3.8,9.6,-8.2],[1.4,11.2,-8.6],[6.8,9.4,-8],[11,11.6,-7.4],[14.6,10.6,-6.8]],
 [[-11.8,12.4,-4.8],[-7.8,15.2,-4.8],[-3,13.8,-5.4],[1.8,15.8,-5.2],[6.8,13.8,-4.8],[10.8,15.0,-5.0],[14,12.4,-5.2]])
import copy
def shift(P,f):
    Q=copy.deepcopy(P)
    for j,r in enumerate(Q):
        for i,p in enumerate(r):
            d=f(j/4,i/6,p); p[0]=round(p[0]+d[0],2);p[1]=round(p[1]+d[1],2);p[2]=round(p[2]+d[2],2)
    return Q
from math import sin,cos,pi
bundle=shift(curl,lambda v,u,p:[-p[0]*.72-2.5,-(p[1]-6.0)*.72,-(p[2]+1)*.7])
roll=shift(curl,lambda v,u,p:[1.2*sin(2*pi*u),1.5*sin(2.6*pi*u+4*v)-.4,1.8*sin(pi*v)*cos(2*pi*u)])
cross=shift(curl,lambda v,u,p:[-1.0*v,-1.4*(v>.8)+1.4*sin(3*pi*u+2)*v+1.0*(v<.1),3.2*max(0,v-.6)*1.9])     # crest reaches forward over the near lip
close=shift(cross,lambda v,u,p:[-(p[0]-1)*.28,-(p[1]-6.0)*.12+1.2*(v<.1),-(p[2]+.6)*.24])
strain=shift(cross,lambda v,u,p:[-(p[0]-1)*.10,2.1*sin(pi*min(1,max(0,(u+v)/2/.62)))**3,1.5*sin(pi*min(1,max(0,(u+v)/2/.62)))**3])
strain2=shift(close,lambda v,u,p:[0,-1.0*sin(pi*min(1,max(0,((u+v)/2-.38)/.62)))**3,2.2*sin(pi*min(1,max(0,((u+v)/2-.38)/.62)))**3])
lean=shift(cross,lambda v,u,p:[.8*v,.5*sin(2*pi*u+1),-.6*v])
apart=shift(close,lambda v,u,p:[(p[0]-1)*.42,(p[1]-6.0)*.22,1.8*(v-.5)])
ids=["fold-far-left","fork","crest-mid","fold-right","lip-left","lip-right","crest-right","crest-left"]
at=[[.20,.52],[.66,.52],[.46,.86],[.88,.50],[.26,.14],[.68,.13],[.76,.88],[.22,.86]]
frm=[[.40,.52],[.64,.50],[.48,.70],[.78,.5],[.36,.28],[.60,.28],[.66,.72],[.32,.72]]
rel=[0,.10,.16,.05,.22,.12,.20,.08]
dr=[[-3.4,.8,1.8],[.3,.4,2.6],[.2,2.8,-1.4],[3.4,.4,1.2],[-2.0,-1.9,2.2],[2.2,-1.8,2.0],[2.6,2.2,-1.0],[-2.6,2.4,-.8]]
ax=[[.2,1,.2],[.7,.5,0],[1,0,.2],[.1,1,-.3],[1,.3,0],[1,-.3,.2],[.9,.2,.4],[.9,-.3,-.3]]
sp=[-62,34,58,70,-54,66,-72,64]
def patches(m,slow=1.0,pull=True): return [{"id":ids[k],"at":at[k],"from":frm[k],"release":f"{m}+{round(rel[k]*slow,2)}","delay":round(.45*slow,2),"drift":dr[k],"axis":ax[k],"spin":sp[k],"peel":[.8,.45,.9,.8,.7,.7,.8,.9][k],"fade":[1.6,2.5] if pull else [8,9],**({"pull":{"to":[1.0,4.6,-1.2],"after":.62,"seconds":.80}} if pull else {})} for k in range(8)]
folds=[{"amount":1.15,"along":2.4,"across":.8,"speed":.42,"sharp":.55,"direction":[.1,.8,.6]},{"amount":.80,"along":-1.6,"across":2.1,"speed":.30,"phase":.2,"sharp":.5,"direction":[.2,.4,.9]},{"amount":.38,"along":4.7,"across":-2.6,"speed":.75,"phase":.6,"sharp":.5,"direction":[0,.7,.7]},{"amount":.15,"along":9.5,"across":5.5,"speed":1.1,"phase":.1,"sharp":.3,"direction":[.3,.7,.6]}]
art=[{"id":"silk","recipe":"painted-silk","resolution":1024,"params":{"palette":"ultramarine","bands":2.1,"swirl":.2,"aspect":2.1,"forkU":.665,"forkV":.55,"forkSize":.08,"stars":60},"quality":{"low":{"resolution":512},"emergency":{"resolution":256}}},
 {"id":"current","recipe":"flow-light","resolution":1024,"params":{"lines":20,"sparks":60},"quality":{"low":{"resolution":512},"emergency":{"resolution":256}}},
 {"id":"glint","recipe":"ember-fleck","resolution":256},{"id":"glow","recipe":"radial-glow","resolution":128}]
stage={"sky":{"top":"#010309","horizon":"#050B1C","ground":"#010206"},"key":{"dir":[-.45,.75,.55],"color":"#BFD4FF","strength":.55,"shadow":True,"center":[0,5,-2],"radius":24},"fill":{"sky":"#16244E","ground":"#0A0C1C"},"rim":{"dir":[.3,.5,-1],"color":"#58C8FF","strength":.8},
 "floor":{"kind":"mirror","color":"#04060C","reflect":.32,"gloss":.7,"blur":.012,"y":0},"bloom":{"strength":.15,"threshold":.85},"vignette":.3,"far":400}
dummy={"id":"dummy","binding":"target","colors":{"all":"#0C111F"},"pose":{"LeftShoulder":[6,0,-26],"RightShoulder":[6,0,26],"Neck":[10,0,0]},"standing":False}
req={"prompt":"Wide ultramarine painted cloth with gold flecks, pulled by two gold threads around a dark target, folding and tearing while each piece keeps its own paint.","traits":["thick folds with a visible underside","near lip in front of the target, crest behind","gold fork travels with its fold","light flows separately from the paint"],"keep":["The fork never slides across the cloth","Pieces inherit the parent's motion"]}
def binds(): return [{"id":"root","kind":"transform","required":True,"label":"Floor point under the cloth, facing away from the viewer"},{"id":"left-hand","kind":"attachment","label":"Caster's left hand"},{"id":"right-hand","kind":"attachment","label":"Caster's right hand"},{"id":"target","kind":"target","required":True,"label":"The enclosed figure","onMissing":"fade"},{"id":"character","kind":"rig","label":"Caster"},
 {"id":"near-hook","kind":"transform","parent":"silk","offset":[.10,.03,.1],"label":"Thread end on the near lip"},{"id":"far-hook","kind":"transform","parent":"silk","offset":[.16,.97,.1],"label":"Thread end on the crest"}]
e={"schemaVersion":2,"id":"living-silk","title":"Living silk closes around its target and comes apart along its own folds","seed":2207,"durationSeconds":6.4,"request":req,
"scene":{"firstShape":"Two gold threads pull a small bright knot of cloth","anticipation":"The sheet opens, rolls and crosses over itself","mainImpact":"split","quietBefore":"The closed fold holds before it gives","aftermath":"Painted pieces peel off and are drawn through the target into gold dust"},
"bindings":binds(),"assets":art,
"markers":[{"id":"pull","time":0},{"id":"open","time":.75},{"id":"wide","time":1.45},{"id":"hold","time":1.95},{"id":"cross","time":3.30},{"id":"split","time":4.15},{"id":"gather","time":5.05},{"id":"dust","time":5.45},{"id":"clear","time":6.3}],"layers":[]}
L=e["layers"].append
L({"id":"silk","kind":"surface","binding":"root","asset":"silk","accent":"current","startMarker":"pull","offsetSeconds":.05,"endMarker":"clear","importance":10,"segments":56,"across":26,"poses":{"bundle":bundle,"curl":curl,"roll":roll,"cross":cross,"lean":lean,"strain":strain,"strain-far":strain2,"close":close,"apart":apart},
 "pose":[["pull+0.05","bundle"],["open+0.1","curl","ease-out"],["wide","roll"],["hold","cross"],["cross","lean"],["cross+0.35","strain"],["cross+0.62","strain-far"],["split-0.03","close","ease-in"],["gather","apart","ease-out"]],
 "folds":folds,"spread":[["pull",.03],["open",.55],["wide",1]],"shapePhase":[["pull",0,"linear"],["clear",6.2]],"tension":[["cross",0],["cross+0.4",.35],["split",1.0],["split+0.4",.2]],
 "flow":[["pull",0,"linear"],["clear",3.4]],"accentTiles":[1.4,1],"accentColor":"#FFE9B8","accentBrightness":[["pull",2.4],["wide",1.0],["split-0.1",1.8],["dust",2.4]],"brightness":1.05,"rimWidth":.006,"rimColor":"#FFC765",
 "seams":{"roughness":.045,"stretch":[1.5,1.5],"edgeColor":"#E79A35","edgeSeconds":.5},"patches":patches("split")})
for h,to,w in (("left-hand","near-hook",.07),("right-hand","far-hook",.05)):
    L({"id":"thread-"+h[:-5],"kind":"bolt","binding":h,"to":to,"startMarker":"pull","endMarker":"gather","segments":4,"roughness":.012,"branches":0,"variants":1,"restrikeRate":0,"width":w,"haloWidth":4,"haloOpacity":.3,"color":"#FFE09A","haloColor":"#FFA93A","reveal":[["pull",0],["pull+0.12",1]],"opacity":[["pull",1],["split",.9],["split+0.3",0]],"importance":7})
L({"id":"sparkle","kind":"stream","binding":"root","offset":[0,7.5,-2],"asset":"glint","startMarker":"open","endMarker":"split","rate":11,"lifetimeSeconds":[.25,.6],"speed":[0,.5],"spreadDegrees":[180,180],"size":[[0,.1],[.35,1.0],[1,.1]],"opacity":[[0,0],[.3,1],[1,0]],"color":"#FFF0CC","lightEmission":1,"lightInfluence":0,"brightness":2.6,"emitter":{"shape":"Box","size":[24,9,7]},"importance":3})
L({"id":"split-dust","kind":"stream","binding":"root","offset":[0,7.2,-1],"asset":"glow","startMarker":"split","offsetSeconds":-.05,"durationSeconds":1.0,"rate":[[0,150],[.5,90],[1,20]],"lifetimeSeconds":[.5,1.2],"speed":[1,5],"spreadDegrees":[180,90],"drag":1.6,"acceleration":[0,-1.4,0],"size":[[0,.20],[1,.03]],"opacity":[[0,1],[.7,.8],[1,0]],"color":[[0,"#FFF8E0"],[.5,"#FFCF6A"],[1,"#C47A24"]],"lightEmission":1,"lightInfluence":0,"brightness":3,"emitter":{"shape":"Box","size":[20,8,5]},"importance":5})
L({"id":"home-dust","kind":"burst","binding":"target","offset":[0,.6,0],"asset":"glow","startMarker":"dust","offsetSeconds":-.25,"count":70,"lifetimeSeconds":[.7,1.2],"speed":[2,9],"spreadDegrees":[180,180],"drag":2.4,"acceleration":[0,1.5,0],"size":[[0,.42],[1,.05]],"opacity":[[0,0],[.12,1],[.6,.8],[1,0]],"color":[[0,"#FFF6DA"],[.5,"#FFCB62"],[1,"#5AA8FF"]],"lightEmission":1,"lightInfluence":0,"brightness":3,"importance":6})
L({"id":"home-glow","kind":"card","binding":"target","offset":[0,.6,1.2],"asset":"glint","faceCamera":True,"startMarker":"dust","offsetSeconds":-.3,"durationSeconds":.6,"size":[[0,.5],[.28,4],[.6,1]],"opacity":[[0,0],[.25,1],[.6,0]],"color":"#FFE7B0","brightness":2.6})
L({"id":"cool-light","kind":"light","binding":"root","offset":[-3,10,7],"startMarker":"pull","endMarker":"clear","brightness":[["pull",.6],["open",3.0],["split",3.4],["gather",2.2],["clear",.3]],"range":30,"color":"#9CC4FF"})
L({"id":"warm-hands","kind":"light","binding":"left-hand","offset":[.8,1,-1],"startMarker":"pull","endMarker":"gather","brightness":[["pull",2.4],["split",1.6],["gather",0]],"range":9,"color":"#FFC25A"})
L({"id":"target-light","kind":"light","binding":"target","offset":[0,1,3],"startMarker":"split","endMarker":"clear","brightness":[["split",0],["dust",1.8],["clear",0]],"range":14,"color":"#FFD27A"})
L({"id":"caster-pose","kind":"pose","binding":"character","clip":"silk-cast","startMarker":"pull","importance":8})
L({"id":"shot","kind":"camera","binding":"root","startMarker":"pull","endMarker":"clear","modes":["cinematic"],
 "position":[["pull",[-4.6,6.0,14.5]],["open",[-4.2,6.6,17.5]],["wide",[-2.6,7.2,20.5]],["cross",[2.4,7.6,20]],["split",[4.2,7.4,18.6]],["gather",[4.2,7.4,20.5]],["clear",[.6,6.8,20.5]]],
 "lookAt":[["pull",[-4.6,5.6,-1]],["open",[-1.4,6.6,-1]],["wide",[.4,7.4,-1]],["split",[.6,7.0,-1]],["gather",[.4,6.6,-1]],["clear",[-1.6,5.6,-1]]],"fov":[["pull",48],["wide",50],["split",48],["clear",47]]})
e["quality"]={"low":{"silk":{"segments":28,"across":12},"split-dust":{"rate":30},"home-dust":{"count":40},"sparkle":{"enabled":False}}}
e["preview"]={"stage":"night","times":[.15,.5,1.35,2.0,2.7,3.3,3.7,4.1,4.4,4.8,5.3,5.8],"in":0,"out":6.0,"set":stage,"character":{"position":[-9.6,0,6.6],"colors":{"all":"#EDE8DC","torso":"#E3B24A","legs":"#2A3358"}},"actors":[dummy],
 "bindings":{"left-hand":{"joint":"LeftWrist"},"right-hand":{"joint":"RightWrist"},"target":{"position":[1.0,4.1,-1.2]}},"views":{"player":{"eye":[-12,8,20],"target":[0,7,-2],"fov":60},"side":{"eye":[24,8,6],"target":[0,7,-2],"fov":55},"threequarter":{"eye":[16,11,16],"target":[0,7,-2],"fov":55}}}
save(e)
# --- the proof: same asset, seed, folds, poses and target; one variable moves at a time ---
p=copy.deepcopy(e); p["id"]="silk-proof"; p["title"]="Silk checks: shape, paint and separation on their own"; p["durationSeconds"]=15.2
p["markers"]=[{"id":"start","time":0},{"id":"paint","time":0},{"id":"shape","time":3.0},{"id":"arc","time":6.0},{"id":"split","time":10.0},{"id":"pieces","time":13.2},{"id":"end","time":15.2}]
s=next(l for l in p["layers"] if l["id"]=="silk")
s.update({"startMarker":"start","endMarker":"end","pose":[["start","roll"],["shape","roll"],["shape+1.5","cross"],["arc","roll"],["arc+2","cross"],["arc+4","close"]],"spread":1,"shapePhase":[["start",1.6,"constant"],["shape",1.6,"linear"],["arc",3.9,"linear"],["split",6.6,"linear"],["pieces",7.4,"ease-out"],["end",7.4]],
 "flow":[["start",0,"linear"],["shape",2.4,"constant"],["arc",2.4,"linear"],["split",4.6,"linear"],["pieces",5.6,"constant"],["end",5.6]],"tension":[["start",0],["split-0.4",0],["split",.6],["split+0.6",0]],"accentBrightness":1.6,
 "patches":[{**q,"drift":[round(x*1.1,2) for x in q["drift"]],"settle":1.5,"spin":round(q["spin"]*.6)} for q in patches("split",2.4,False)]})
keep={"silk","cool-light"}
p["layers"]=[l for l in p["layers"] if l["id"] in keep]+[{"id":"shot","kind":"camera","binding":"root","startMarker":"start","endMarker":"end","modes":["cinematic"],
 "position":[["start",[0,7.4,20.5]],["arc",[0,7.4,20.5]],["arc+2",[12,8,16.5]],["split",[18,8,9.2]],["split+0.01",[1.5,7.6,17]],["end",[1.5,7.6,17]]],"lookAt":[["start",[.4,7.2,-1]],["split",[.4,7,-1]],["split+0.01",[.6,7,-1]],["end",[.6,7,-1]]],"fov":[["start",50]]}]
c=next(l for l in p["layers"] if l["id"]=="cool-light"); c.update({"startMarker":"start","endMarker":"end","brightness":3.2})
p["layers"][-1]["position"]=[["start",[0,7.4,20.5]],["arc",[0,7.4,20.5]],["arc+1",[5.6,7.7,19.6]],["arc+2",[10.6,8,17.0]],["arc+3",[14.8,8,13.2]],["split",[17.6,8,8.8],"constant"],["split+0.02",[1.5,7.6,17.5]],["end",[1.5,7.6,17.5]]]
p["bindings"]=[b for b in p["bindings"] if b["id"] in("root","target")]
p["assets"]=art[:2]; p["quality"]={"low":{"silk":{"segments":28,"across":12}}}
p["scene"]={"firstShape":"The open sheet at rest","anticipation":"Paint moves on still folds, then folds move with still paint","mainImpact":"split","quietBefore":"A 60 degree look around","aftermath":"Pieces stop and hold beside each other"}
p["preview"]={"stage":"night","times":[.2,1.5,2.8,3.6,4.6,5.8,7,8.5,9.9,10.6,11.4,13.6],"in":0,"out":15.2,"set":stage,"actors":[dummy],"bindings":{"target":{"position":[1.0,4.1,-1.2]}},"views":e["preview"]["views"]}
save(p)
K=lambda t,l,q,**k:{"t":t,"label":l,**k,"pose":q}
st=lambda a=16,b=-14:{"LeftHip":[a,6,-8],"LeftKnee":[-12,0,0],"RightHip":[b,-6,8],"RightKnee":[-14,0,0]}
clip({"id":"silk-cast","title":"Two hands haul a cloth open, cross and rip","rig":"r15","durationSeconds":6.4,"keys":[
 K(0,"grip",{"Root":{"rot":[-6,18,0],"move":[0,-.25,.2]},"Waist":[-6,14,0],"Neck":[6,-20,0],"LeftShoulder":[84,0,-20],"LeftElbow":[14,0,0],"RightShoulder":[104,0,18],"RightElbow":[20,0,0],**st(22,-20)}),
 K(.75,"haul",{"Root":{"rot":[-10,-14,0],"move":[0,-.35,.6]},"Waist":[-10,-16,0],"Neck":[10,10,0],"LeftShoulder":[70,0,-48],"LeftElbow":[62,0,0],"RightShoulder":[142,0,26],"RightElbow":[34,0,0],**st(28,-10)},ease="ease-out"),
 K(1.75,"spread",{"Root":{"rot":[-3,0,0],"move":[0,-.18,.3]},"Waist":[-6,0,0],"Neck":[12,0,0],"LeftShoulder":[78,0,-74],"LeftElbow":[22,0,0],"RightShoulder":[128,0,58],"RightElbow":[18,0,0]}),
 K(3.3,"cross the lines",{"Root":{"rot":[2,14,0],"move":[0,-.28,-.1]},"Waist":[4,16,0],"Neck":[8,-10,0],"LeftShoulder":[96,0,34],"LeftElbow":[30,0,0],"RightShoulder":[120,0,-26],"RightElbow":[40,0,0],**st(24,-20)}),
 K(4.05,"clench",{"Root":{"rot":[6,8,0],"move":[0,-.42,-.1]},"Waist":[8,10,0],"Neck":[2,-6,0],"LeftShoulder":[88,0,22],"LeftElbow":[74,0,0],"RightShoulder":[94,0,-16],"RightElbow":[78,0,0]},ease="ease-in"),
 K(4.3,"rip",{"Root":{"rot":[-6,-6,0],"move":[0,-.2,.2]},"Waist":[-10,-8,0],"Neck":[8,4,0],"LeftShoulder":[74,0,-92],"LeftElbow":[16,0,0],"RightShoulder":[86,0,94],"RightElbow":[14,0,0],**st(18,-18)},ease="ease-out"),
 K(5.1,"draw it in",{"Root":{"rot":[0,4,0],"move":[0,-.15,.1]},"Waist":[0,4,0],"Neck":[6,-4,0],"LeftShoulder":[70,0,-28],"LeftElbow":[40,0,0],"RightShoulder":[84,0,20],"RightElbow":[34,0,0]}),
 K(5.95,"release",{"Root":{"rot":[0,0,0],"move":[0,-.05,0]},"Waist":[0,0,0],"Neck":[4,0,0],"LeftShoulder":[14,0,-14],"LeftElbow":[16,0,0],"RightShoulder":[20,0,14],"RightElbow":[18,0,0],**st(8,-8)})]})
