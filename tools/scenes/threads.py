from lib import *
import numpy as np
# poses: 4 rails (far/top edge .. near/bottom edge) x 9 points along
X=[-14,-10.5,-7,-3.5,0,4,8,12,16.5]
def pose(top,bot,zt,zb,bulge=0,xs=0):
    out=[]
    for r in range(4):
        f=r/3; row=[]
        for i in range(9):
            y=top[i]*(1-f)+bot[i]*f; z=zt[i]*(1-f)+zb[i]*f+bulge*np.sin(np.pi*f)*(1 if i%2 else -.7)
            row.append([round(X[i]+xs*(f-.5)*np.sin(i*1.3),2),round(float(y),2),round(float(z),2)])
        out.append(row)
    return out
z0=[-10]*9
poses={
 "line": pose([8.2,8.9,9.8,9.4,9.8,9.3,9.6,10.3,11.2],[7.9,8.3,8.9,8.6,8.9,8.5,8.8,9.6,10.6],z0,[-9.6]*9),
 "strip": pose([8.3,9.9,10.9,10.1,10.7,9.6,9.8,10.5,10.8],[7.9,7.7,8.2,7.6,7.6,7.0,7.4,8.6,9.8],[-11]*9,[-8.5]*9,.8),
 "crest": pose([8.6,12.2,15.2,13.0,10.4,10.8,11.8,9.8,6.2],[8.1,7.6,7.0,3.9,5.8,6.4,4.6,3.6,5.6],[-9,-12,-14,-13,-10,-12,-13,-11,-9],[-9,-6,-4.5,-6,-8,-7,-5,-6,-8],2.4,1.2),
 "roll": pose([9.2,10.2,14.6,11.0,14.8,12.2,9.6,11.0,7.0],[8.7,6.8,7.2,6.6,4.4,5.6,6.6,3.4,5.2],[-9,-11,-14,-11,-14,-13,-10,-12,-9],[-9,-7,-5,-8,-4.6,-6,-8,-5.5,-8],-2.2,-1.4),
 "strain": pose([10.4,11.4,12.6,10.2,12.2,10.2,9.6,9.0,8.4],[8.0,7.0,6.4,6.6,4.6,6.0,5.4,4.4,6.6],[-10,-12,-12,-11,-13,-11,-11,-11,-9],[-9,-7,-6,-8,-6,-7,-7,-6,-8],2.0,1.0),
 "ruin": pose([11.2,12.2,12.0,9.8,10.6,8.8,8.4,7.6,8.6],[8.0,7.2,6.0,5.6,4.4,5.2,5.0,4.8,7.0],[-10,-12,-12,-11,-12,-11,-10,-10,-9],[-9,-7,-6,-8,-6,-7,-7,-6,-8],1.6,1.8)}
T=[3.2,5.6,-15.5]   # where the target hangs
def P(i,at,frm,rel,delay,drift,axis,spin,peel,pull,fade): return {"id":i,"at":at,"from":frm,"release":rel,"delay":delay,"drift":drift,"axis":axis,"spin":spin,"peel":peel,"fade":fade,"pull":{"to":[T[0],T[1]+1.4,T[2]],"after":pull[0],"seconds":pull[1]}}
def grow(p,k,kx):  # wider and taller about the middle, so the sheet owns the picture
    return [[[round(x*kx,2),round(9.2+(y-8.6)*k,2),round(z*1.05,2)] for x,y,z in r] for r in p]
poses={k:grow(v,1.0 if k in('line','strip') else 1.42,1.0 if k in('line','strip') else 1.12) for k,v in poses.items()}
def behind(p,back=11.5,cam=(0,7.2,17)):  # hang the sheet beyond the target and keep its size in the picture, so the figure reads against the paint
    out=[]
    for r in p:
        row=[]
        for x,y,z in r:
            q=(cam[2]-(z*.8-1.5-back))/(cam[2]-z); row.append([round(x*q,2),round(cam[1]+(y-cam[1])*q,2),round(z*.8-1.5-back,2)])
        out.append(row)
    return out
poses={k:behind(v) for k,v in poses.items()}
e={"schemaVersion":2,"id":"painted-threads","title":"Threads gather into a painted sheet, tear, and set the target alight","seed":8134,"durationSeconds":8.6,
"request":{"prompt":"Recreate the timing and sequence of the supplied purple-and-gold reference: threads, a wide sheet, a tear into strips, one lit target, a held near-black pause, then a wide fire that cools to blue and violet.",
 "traits":["fine crossing threads","sheet spans most of the frame","pieces keep their own paint","200 ms near-black hold","hot cores, cool outer lobes"],"keep":["The hold before ignition stays empty","The quiet blue-violet tail"]},
"scene":{"firstShape":"Fine diagonal threads from the caster's hands past a hanging dummy","anticipation":"The sheet opens, strains and tears","mainImpact":"ignite","quietBefore":"0.2 s of near black","aftermath":"Blue and violet plumes rise and thin out"},
"bindings":[{"id":"root","kind":"transform","required":True,"label":"Middle of the floor between caster and target. The scene faces its front."},
 {"id":"left-hand","kind":"attachment","label":"Caster's left hand"},{"id":"right-hand","kind":"attachment","label":"Caster's right hand"},
 {"id":"target","kind":"target","required":True,"label":"The hanging dummy","onMissing":"fade"},{"id":"character","kind":"rig","label":"Caster"}],
"assets":[{"id":"silk","recipe":"painted-silk","resolution":1024,"params":{"palette":"violet","bands":2.6,"swirl":0.07,"aspect":3.0,"forkU":0.56,"forkV":0.46,"forkSize":0.075,"stars":40},"quality":{"low":{"resolution":512},"emergency":{"resolution":256}}},
 {"id":"current","recipe":"flow-light","resolution":1024,"params":{"lines":30,"sparks":30},"quality":{"low":{"resolution":512},"emergency":{"resolution":256}}},
 {"id":"glint","recipe":"ember-fleck","resolution":256},{"id":"glow","recipe":"radial-glow","resolution":128},{"id":"streak","recipe":"tapered-streak","resolution":128},
 {"id":"fire","recipe":"smoke-burst","resolution":2048,"params":{"grid":8,"insetPx":8,"lifetimeSeconds":2.2,"frames":70,"gridResolution":80,"vorticity":0.9,"launch":5.0,"heat":2.4,"dissolveFrames":80,"samples":20,"timeoutSeconds":1800,"grade":"fire","seed":8134},"quality":{"low":{"resolution":1024},"emergency":{"static":True}}},
 {"id":"cold","recipe":"smoke-burst","resolution":2048,"params":{"grid":8,"insetPx":8,"lifetimeSeconds":2.2,"frames":70,"gridResolution":80,"vorticity":0.9,"launch":5.0,"heat":2.4,"dissolveFrames":80,"samples":20,"timeoutSeconds":1800,"grade":"violet","seed":8134},"quality":{"low":{"resolution":1024},"emergency":{"static":True}}},
 {"id":"wisp","recipe":"nebula-wisp","resolution":512}],
"markers":[{"id":"threads","time":0},{"id":"gather","time":0.35},{"id":"open","time":0.85},{"id":"full","time":1.55},{"id":"migrate","time":2.55},{"id":"tear","time":3.15},{"id":"whip","time":3.95},{"id":"alone","time":4.45},
 {"id":"dark","after":"alone","offsetSeconds":0.6},{"id":"ignite","after":"dark","offsetSeconds":0.2},{"id":"flash","after":"ignite","offsetSeconds":0.05},{"id":"spread","after":"ignite","offsetSeconds":0.6},{"id":"cool","after":"ignite","offsetSeconds":0.85},{"id":"quiet","after":"ignite","offsetSeconds":1.55},{"id":"clear","after":"ignite","offsetSeconds":3.35}],
"layers":[]}
L=e["layers"].append
# crossing threads
for i,(a,b,c,w,op,t0,t1) in enumerate([([-15,5.6,-9],[17,11.2,-10],"#FFE9C4",.035,.9,0,1.0),([-11,13,-13],[17,2.6,-12],"#C4632E",.03,.7,0,1.5),([-13,8.4,-12],[12,3.4,-11],"#E6C79A",.025,.55,0,1.2),([-3.5,1.4,-6],[11,12.6,-13],"#FFDCA0",.03,.6,0.02,.8),([-9,2,-8],[15,8,-14],"#8E5BD8",.03,.5,.1,1.7)]):
    L({"id":f"thread-{i+1}","kind":"bolt","binding":"root","offset":a,"to":[round(b[k]-a[k],2) for k in range(3)],"startMarker":"threads","offsetSeconds":t0,"durationSeconds":t1-t0+.5,"segments":3,"roughness":0.004,"branches":0,"variants":1,"restrikeRate":0,"width":w,"haloWidth":3,"haloOpacity":.25,"color":c,"haloColor":c,"opacity":[[0,op*.6],[.25,op],[t1-t0+.2,op],[t1-t0+.5,0]],"importance":4})
for h,to,c in (("left-hand",[-8.0,8.4,-10],"#FFCF7A"),("right-hand",[3.0,6.4,-11],"#FFF0C8")):
    L({"id":f"tether-{h[:-5]}","kind":"bolt","binding":h,"to":"hook-"+h[:-5],"startMarker":"threads","endMarker":"whip","segments":3,"roughness":.006,"branches":0,"variants":1,"restrikeRate":0,"width":.045,"haloWidth":4,"haloOpacity":.3,"color":c,"haloColor":"#FFB050","opacity":[["threads",.8],["tear",.75],["whip",0]],"importance":6})
    e["bindings"].append({"id":"hook-"+h[:-5],"kind":"transform","parent":"root","offset":to,"label":"Where that hand's thread meets the cloth"})
L({"id":"silk","kind":"surface","binding":"root","asset":"silk","accent":"current","startMarker":"gather","endMarker":"dark","importance":10,"segments":56,"across":18,"poses":poses,
 "pose":[["gather","line"],["open-0.1","strip"],["full","crest"],["migrate","roll"],["tear+0.35","strain"],["alone","ruin"]],
 "folds":[{"amount":.95,"along":2.3,"across":.35,"speed":.55,"sharp":.5,"direction":[0,.9,.35]},{"amount":.7,"along":-1.2,"across":1.1,"speed":.38,"phase":.3,"sharp":.4,"direction":[.1,.2,1]},{"amount":.20,"along":6.5,"across":1.7,"speed":1.1,"phase":.6,"direction":[0,1,.4]},{"amount":.09,"along":15,"across":-2.4,"speed":1.8,"direction":[0,1,.2]}],
 "pins":[[0,.5,.10]],"shapePhase":[["gather",0,"linear"],["alone",4.075,"linear"],["clear",8.2]],"spread":[["gather",.012],["gather+0.25",.10],["open",.62],["full-0.15",1]],"flow":[["gather",0,"linear"],["alone",2.087,"linear"],["clear",4.2]],
 "accentTiles":[1.6,1],"accentColor":"#FFE2B8","accentBrightness":[["gather",3.2],["open",1.6],["full",1.5],["tear",1.9],["whip",2.2]],"brightness":1.65,"rimWidth":.007,"rimColor":"#FF9E5C",
 "opacity":[["alone-0.05",1],["alone+0.15",0]],
 "seams":{"roughness":.035,"stretch":[.55,3.2],"edgeColor":"#E08A35","edgeSeconds":.4},
 "patches":[P("upper-left",[.12,.18],[.30,.35],"tear",.55,[-2.4,3.4,1.5],[1,.2,0],-70,1.2,(.55,.75),[0.72,1.37]),
  P("lower-left",[.20,.70],[.32,.5],"tear+0.08",.5,[-1.0,-2.2,2.4],[1,0,.3],85,1.0,(.62,.7),[0.77,1.37]),
  P("left-mid",[.33,.42],[.40,.45],"tear+0.16",.5,[-1.2,1.4,2.2],[1,.3,0],-120,.8,(.5,.65),[0.67,1.27]),
  P("fork-strip",[.55,.47],[.48,.5],"tear+0.22",.45,[.4,1.9,1.4],[1,0,-.35],46,.7,(.5,.62),[0.77,1.32]),
  P("under-mid",[.52,.84],[.46,.7],"tear+0.10",.6,[.2,-3.4,.8],[1,0,.2],-95,1.3,(.5,.7),[0.62,1.22]),
  P("crown",[.60,.12],[.5,.25],"tear+0.05",.5,[1.0,3.6,-1.2],[1,-.2,0],110,1.2,(.55,.7),[0.62,1.22]),
  P("right-mid",[.76,.36],[.7,.45],"tear+0.18",.5,[2.6,1.0,.6],[1,.2,0],-60,1.0,(.45,.75),[0.72,1.32]),
  P("right-low",[.86,.74],[.72,.62],"tear+0.06",.5,[3.0,-1.8,1.2],[1,0,-.3],75,1.0,(.5,.75),[0.72,1.32])]})
# the last strip: kicks up at 4.20
strip={"gather":[[[-6,4.6,-8],[-3,4.9,-8.4],[0,5.6,-9.4],[2.4,6.6,-10.4],[3.4,8.4,-11]],[[-6,4.2,-7.8],[-3,4.3,-8],[0,4.9,-8.9],[2.9,6.0,-10],[4.3,8.0,-10.8]],[[-6,3.9,-7.4],[-3,3.8,-7.6],[.2,4.2,-8.4],[3.4,5.3,-9.6],[5.2,7.5,-10.6]]],
 "kick":[[[-5,6.2,-8],[-1.5,5.0,-8.6],[1.6,5.8,-10],[3.4,9.6,-11],[5.6,15.0,-11.5]],[[-5,5.9,-7.8],[-1.5,4.4,-8.2],[2.1,5.0,-9.6],[4.3,9.2,-10.6],[6.4,15.4,-11.2]],[[-5,5.6,-7.5],[-1.5,3.9,-7.8],[2.6,4.2,-9.2],[5.2,8.8,-10.2],[7.4,15.8,-10.8]]],
 "gone":[[[2.6,6.4,-11],[2.8,7,-11],[3.2,9,-11],[4.6,13,-11.2],[8.4,17.8,-11.5]],[[2.7,6.3,-10.9],[2.9,6.9,-10.9],[3.4,8.9,-10.9],[4.9,13,-11],[8.8,17.9,-11.3]],[[2.8,6.2,-10.8],[3.0,6.8,-10.8],[3.6,8.8,-10.8],[5.2,13,-10.8],[9.2,18,-11.1]]]}
L({"id":"last-strip","kind":"surface","binding":"root","asset":"silk","accent":"current","startMarker":"tear","offsetSeconds":.62,"endMarker":"dark","importance":8,"segments":40,"across":8,"poses":strip,
 "pose":[["tear+0.62","gather"],["whip+0.25","kick","ease-out"],["alone+0.12","gone"]],"folds":[{"amount":.42,"along":2.1,"across":.4,"speed":1.6,"sharp":.4,"direction":[.6,.7,.4]},{"amount":.10,"along":9,"across":1.5,"speed":2.4,"direction":[.3,1,.2]}],
 "shapePhase":[["tear",0,"linear"],["alone+0.6",2]],"flow":[["tear",0,"linear"],["alone+0.6",2.6]],"spread":[["tear+0.62",.02],["whip",1],["whip+0.32",.85],["alone+0.1",.01]],"accentTiles":[1.2,1],"accentColor":"#FFE2B8","accentBrightness":2.0,"brightness":1.2,"rimWidth":.02,"rimColor":"#FF9E5C","opacity":[["alone",1],["alone+0.14",0]]})
# glints
L({"id":"line-glints","kind":"stream","binding":"root","offset":[1,10,-19],"asset":"glint","startMarker":"threads","offsetSeconds":.25,"durationSeconds":1.0,"rate":22,"lifetimeSeconds":[.15,.4],"speed":[0,.6],"spreadDegrees":[180,180],"size":[[0,.2],[.3,1.5],[1,.1]],"opacity":[[0,0],[.25,1],[1,0]],"color":"#FFE8C0","lightEmission":1,"lightInfluence":0,"brightness":3,"emitter":{"shape":"Box","size":[24,1.4,1]},"importance":4})
L({"id":"sheet-glints","kind":"stream","binding":"root","offset":[1,9,-15],"asset":"glint","startMarker":"open","endMarker":"tear","rate":9,"lifetimeSeconds":[.2,.5],"speed":[0,.6],"spreadDegrees":[180,180],"size":[[0,.1],[.35,1.6],[1,.1]],"opacity":[[0,0],[.3,1],[1,0]],"color":"#FFE8C0","lightEmission":1,"lightInfluence":0,"brightness":2.4,"emitter":{"shape":"Box","size":[36,8,4]},"importance":3})
L({"id":"stress-glints","kind":"stream","binding":"root","offset":[1.5,8.6,-14.5],"asset":"glint","startMarker":"tear","offsetSeconds":-.05,"durationSeconds":.95,"rate":[[0,46],[.6,40],[.95,6]],"lifetimeSeconds":[.15,.45],"speed":[.2,2],"spreadDegrees":[180,180],"size":[[0,.3],[.25,2.3],[1,.1]],"opacity":[[0,0],[.15,1],[1,0]],"color":"#FFF1D2","lightEmission":1,"lightInfluence":0,"brightness":4,"emitter":{"shape":"Box","size":[34,7,4]},"importance":5})
L({"id":"tear-flecks","kind":"stream","binding":"root","offset":[4,8.4,-18],"asset":"glow","startMarker":"tear","durationSeconds":1.0,"rate":[[0,140],[.7,110],[1,10]],"lifetimeSeconds":[.3,.8],"speed":[1,5],"spreadDegrees":[80,40],"drag":1.6,"acceleration":[1.5,-2,0],"size":[[0,.22],[1,.03]],"opacity":[[0,1],[.7,.8],[1,0]],"color":[[0,"#FFF6DE"],[.5,"#FFC25A"],[1,"#C0501C"]],"lightEmission":1,"lightInfluence":0,"brightness":3,"emitter":{"shape":"Box","size":[20,4,3]},"importance":4})
L({"id":"silk-light","kind":"light","binding":"root","offset":[-2,8,-6],"startMarker":"gather","endMarker":"dark","brightness":[["gather",0],["open",1.0],["tear",1.1],["alone",0]],"range":30,"color":"#A066FF"})
L({"id":"warm-hands","kind":"light","binding":"root","offset":[-1.5,6.5,4.5],"startMarker":"threads","endMarker":"dark","brightness":[["threads",3.0],["open",2.4],["full",.95],["whip",.85],["alone",1.0],["dark-0.12",.8],["dark",0]],"range":17,"color":"#FFB62E"})
# one lit target
L({"id":"ember-target","kind":"highlight","binding":"target","startMarker":"threads","endMarker":"clear","color":[["threads","#FFC23C"],["alone","#FFD65C"],["ignite","#FFF2CC"],["cool","#FFFFFF"],["quiet","#8E86FF"]],"opacity":[["threads",.55],["open",.42],["full",0],["whip",0],["alone",.95],["dark-0.14",.85],["dark",.0],["ignite",0],["flash",1],["quiet",.7],["clear-0.8",0]],"importance":9})
L({"id":"target-glow","kind":"card","binding":"target","offset":[0,3,0],"asset":"glow","faceCamera":True,"startMarker":"whip","offsetSeconds":.2,"endMarker":"dark","size":7,"opacity":[["whip+0.2",0],["alone",.55],["dark-0.14",.45],["dark",0]],"color":"#FFB42E","brightness":1.0})
L({"id":"last-tether","kind":"bolt","binding":"right-hand","to":"hook-right","startMarker":"whip","endMarker":"dark","segments":3,"roughness":.004,"branches":0,"variants":1,"restrikeRate":0,"width":.03,"haloWidth":3,"haloOpacity":.25,"color":"#FFE0A0","haloColor":"#FFB050","opacity":[["whip",0],["alone",.75],["dark-0.15",.6],["dark",0]]})
# ignition
L({"id":"spark","kind":"card","binding":"target","offset":[0,3,.6],"asset":"glint","faceCamera":True,"startMarker":"ignite","durationSeconds":.12,"size":[[0,.6],[.05,9],[.12,2]],"opacity":[[0,1],[.08,1],[.12,0]],"color":"#FFF1D0","brightness":5})
for i,(d,ln) in enumerate((([-1,.05,.1],26),([1,.10,-.05],24),([-.72,.55,0],11),([.35,-.3,.9],20),([-.5,-.25,.8],18),([.8,-.22,.5],20))):
    L({"id":f"cross-streak-{i+1}","kind":"bolt","binding":"target","offset":[0,3,0],"to":[round(x*ln,2) for x in d],"startMarker":"flash","offsetSeconds":-.03,"durationSeconds":.34,"segments":3,"roughness":.003,"branches":0,"variants":1,"restrikeRate":0,"width":[[0,.02],[.06,.16],[.34,.01]],"haloWidth":5,"haloOpacity":.3,"color":"#FFF3DC","haloColor":"#FF8A30","reveal":[[0,0],[.10,1]],"opacity":[[0,1],[.16,.9],[.34,0]],"flash":True})
def fire(i,asset,off,t0,n,life,size,speed,spread,col,br,op,emit=.55,ext=[2,1,2],acc=[0,3.0,0],rot=[-35,35]):
    size=[[a,round(b*1.35,1)] for a,b in size]; off=[round(off[0]*1.25,1),off[1],off[2]]; ext=[round(ext[0]*1.2,1),*ext[1:]]; emit=round(emit*.62,2)
    L({"id":i,"kind":"burst","binding":"target","offset":off,"asset":asset,"startMarker":"flash","offsetSeconds":t0,"count":n,"lifetimeSeconds":round(sum(life)/2,2),"speed":speed,"spreadDegrees":spread,"drag":1.5,"acceleration":acc,"size":size,"opacity":op,"color":col,"rotationDegrees":rot,"rotationSpeed":[-14,14],"lightEmission":emit,"lightInfluence":0,"brightness":br,"emitter":{"shape":"Box","size":ext},"importance":9})
O=[[0,0],[.05,1],[.55,.92],[.8,.5],[1,0]]
fire("core-first","fire",[0,3.5,-1],0,3,[.9,1.2],[[0,3],[.12,10],[1,15]],[2,6],[70,70],"#FFFFFF",3.4,O,.7)
fire("core-left","fire",[-7,3.5,-2],.10,4,[1.0,1.5],[[0,4],[.15,12],[1,17]],[3,8],[60,60],"#FFFFFF",3.0,O,.6,[7,2,3])
fire("core-right","fire",[6,3.2,-3],.16,4,[1.0,1.5],[[0,4],[.15,11],[1,16]],[3,8],[60,60],"#FFFFFF",2.8,O,.6,[7,2,3])
fire("red-bank","fire",[1,3,-6],.24,6,[1.2,1.8],[[0,5],[.2,13],[1,19]],[3,9],[70,50],"#FF6A48",1.8,O,.45,[26,2,3])
fire("cold-left","cold",[-13,4,-7],.20,6,[1.5,2.3],[[0,5],[.2,13],[1,22]],[3,8],[60,50],"#FFFFFF",1.9,[[0,0],[.08,.95],[.5,.8],[1,0]],.5,[9,4,4])
fire("cold-right","cold",[14,4,-7],.26,6,[1.5,2.3],[[0,5],[.2,13],[1,22]],[3,8],[60,50],"#FFFFFF",1.9,[[0,0],[.08,.95],[.5,.8],[1,0]],.5,[9,4,4])
fire("cold-rise","cold",[1,7,-9],.45,7,[1.7,2.6],[[0,6],[.25,15],[1,25]],[4,9],[50,30],"#E4DEFF",1.5,[[0,0],[.12,.8],[.45,.6],[1,0]],.55,[28,3,3],[0,4.5,0])
fire("ember-rise","fire",[3,6,-7],.62,4,[1.2,1.9],[[0,4],[.25,9],[1,14]],[5,10],[30,30],"#FF7A40",1.5,[[0,0],[.12,.8],[.45,.6],[1,0]],.5,[16,3,3],[0,5,0])
L({"id":"tail-plumes","kind":"stream","binding":"target","offset":[0,2,-9],"asset":"cold","startMarker":"cool","endMarker":"clear","endOffsetSeconds":-1.3,"rate":6,"lifetimeSeconds":1.9,"speed":[4,7],"spreadDegrees":[22,14],"acceleration":[0,3,0],"drag":.8,"size":[[0,7],[1,24]],"squash":.3,"opacity":[[0,0],[.28,0],[.60,.26],[.78,.17],[1,0]],"color":[[0,"#FFFFFF"],[1,"#C9C4FF"]],"rotationDegrees":[-60,60],"lightEmission":.5,"lightInfluence":0,"brightness":1.15,"emitter":{"shape":"Box","size":[34,2,4]},"importance":6})
L({"id":"flash-core","kind":"card","binding":"target","offset":[0,3.4,1],"asset":"glow","faceCamera":True,"startMarker":"flash","offsetSeconds":-.02,"durationSeconds":.75,"size":[[0,3],[.06,26],[.4,52],[.75,60]],"opacity":[[0,1],[.12,.95],[.45,.65],[.75,0]],"color":[[0,"#FFFFFF"],[.75,"#FFC07A"]],"brightness":[[0,1.7],[.2,1.2],[.75,.6]],"flash":True})
L({"id":"flecks","kind":"burst","binding":"target","offset":[0,4,-1],"asset":"glow","startMarker":"flash","offsetSeconds":.12,"count":240,"lifetimeSeconds":[.8,2.7],"speed":[8,34],"spreadDegrees":[88,60],"drag":1.7,"acceleration":[0,1.2,0],"size":[[0,.34],[.7,.24],[1,.02]],"opacity":[[0,1],[.7,.9],[1,0]],"color":[[0,"#FFFFFF"],[.4,"#FFE3C8"],[1,"#A48CFF"]],"lightEmission":1,"lightInfluence":0,"brightness":3.4,"emitter":{"shape":"Box","size":[14,2,4]},"importance":6})
L({"id":"late-flecks","kind":"stream","binding":"target","offset":[0,3,-4],"asset":"glow","startMarker":"cool","endMarker":"clear","endOffsetSeconds":-1.5,"rate":[["cool",42],["quiet",16],["clear-1.5",3]],"lifetimeSeconds":[.8,1.5],"speed":[1,4],"spreadDegrees":[40,40],"acceleration":[0,2,0],"size":[[0,.05],[.3,.24],[1,.02]],"opacity":[[0,0],[.2,1],[1,0]],"color":[[0,"#FFE8D6"],[1,"#8D7BFF"]],"lightEmission":1,"lightInfluence":0,"brightness":2.4,"emitter":{"shape":"Box","size":[34,14,6]},"importance":4})
L({"id":"floor-rays","kind":"stream","binding":"target","offset":[-2,-5.1,8],"asset":"streak","startMarker":"flash","durationSeconds":.5,"rate":60,"lifetimeSeconds":[.25,.6],"speed":[14,30],"spreadDegrees":[180,3],"rotation":[90,0,0],"size":[[0,1.5],[1,5]],"squash":2.2,"opacity":[[0,0],[.2,.5],[1,0]],"color":"#FFD9A0","lightEmission":1,"lightInfluence":0,"brightness":1.2,"orientation":"VelocityParallel","emitter":{"shape":"Box","size":[30,14,.1]},"importance":3})
L({"id":"fire-light","kind":"light","binding":"target","offset":[-1,5,9],"startMarker":"flash","endMarker":"clear","brightness":[["flash",0],["flash+0.05",5.5],["spread",4.2],["cool",2.0],["quiet",.7],["clear",0]],"range":44,"color":[["flash","#FFF1DA"],["spread","#FFDDA8"],["cool","#FF9A6A"],["quiet","#7568FF"]]})
L({"id":"flash-front","kind":"light","binding":"root","offset":[2,7,7],"startMarker":"flash","durationSeconds":1.1,"brightness":[[0,0],[.05,2.6],[.5,1.4],[1.1,0]],"range":26,"color":"#FFF3DE","flash":True})
L({"id":"drop","kind":"post","startMarker":"dark","offsetSeconds":-.14,"endMarker":"ignite","endOffsetSeconds":.03,"brightness":[["dark-0.14",0],["dark",-.03]],"tint":[["dark-0.14","#FFFFFF"],["dark","#3A3030"],["ignite","#3A3030"],["ignite+0.03","#FFFFFF"]]})
L({"id":"caster-pose","kind":"pose","binding":"character","clip":"threads-cast","startMarker":"threads","importance":8})
L({"id":"shot","kind":"camera","binding":"root","startMarker":"threads","endMarker":"clear","modes":["cinematic"],
 "position":[["threads",[0.4,5.4,8.6]],["gather",[.4,5.5,9.2]],["open",[.3,5.8,13]],["full",[0,5.6,14.8]],["migrate",[1.0,5.8,15.2]],["tear+0.45",[-.8,5.6,14.6]],["whip+0.25",[-.2,5.6,13]],["alone+0.1",[.3,5.4,9.4]],["dark",[.4,5.3,9.0]],["flash+0.05",[.4,5.2,9.0]],["spread",[.2,4.4,16]],["quiet",[0,4.6,17.5]],["clear",[0,4.8,18]]],
 "lookAt":[["threads",[1.2,5.0,-8]],["open",[1.0,6.4,-8]],["full",[.9,7.9,-9]],["tear+0.45",[.6,7.4,-9]],["whip+0.25",[.9,7.6,-9]],["alone+0.1",[1.3,5.4,-8]],["flash+0.05",[1.3,5.6,-8]],["spread",[1.0,8.6,-9]],["clear",[1.0,9.2,-9]]],
 "fov":[["threads",50],["full",55],["whip",54],["alone",50],["spread",52]],"shake":[["flash",0],["flash+0.05",.16],["spread",.02],["cool",0]]})
e["quality"]={"low":{"silk":{"segments":28,"across":8},"flecks":{"count":60},"tear-flecks":{"rate":30},"cold-rise":{"enabled":False},"red-bank":{"count":3},"cold-left":{"count":3},"cold-right":{"count":3},"late-flecks":{"enabled":False},"floor-rays":{"enabled":False},"tail-plumes":{"rate":3}}}
black={"top":"#000000","horizon":"#000000","ground":"#000000"}
e["preview"]={"stage":"night","times":[.2,.6,1.55,2.55,3.6,4.2,4.6,5.15,5.3,5.85,6.35,7.15],"in":0,"out":8.2,
 "set":{"sky":black,"key":{"dir":[-.3,.6,.75],"color":"#FFB33A","strength":.10},"fill":{"sky":"#2A1C10","ground":"#100A06"},"rim":{"dir":[0,.3,-1],"color":"#7A4CFF","strength":.5},"floor":{"kind":"mirror","color":"#050506","reflect":.12,"gloss":.5,"blur":.03,"y":0},"bloom":{"strength":.17,"threshold":.8},"vignette":.2,"far":400},
 "character":{"position":[-2.2,0,0],"colors":{"all":"#E8B23A"}},
 "actors":[{"id":"dummy","binding":"target","colors":{"all":"#070406"},"pose":{"LeftShoulder":[0,0,-78],"RightShoulder":[0,0,78],"LeftHip":[0,0,-6],"RightHip":[0,0,6]},"scale":.8}],
 "bindings":{"left-hand":{"joint":"LeftWrist"},"right-hand":{"joint":"RightWrist"},"target":{"position":T}},
 "views":{"player":{"eye":[0,8,24],"target":[0,7,-8],"fov":60},"side":{"eye":[26,8,6],"target":[1,8,-9],"fov":55},"threequarter":{"eye":[20,10,12],"target":[1,8,-9],"fov":55}}}
e["auditExceptions"]={}
save(e)
K=lambda t,l,p,**k:{"t":t,"label":l,**k,"pose":p}
legs=lambda a=8,b=-8:{"LeftHip":[a,6,-7],"LeftKnee":[-8,0,0],"RightHip":[b,-6,7],"RightKnee":[-8,0,0]}
clip({"id":"threads-cast","title":"Two hands pull threads, tear, point and recoil","rig":"r15","durationSeconds":8.5,"keys":[
 K(0,"hands up and wide",{"Root":{"rot":[0,-4,0],"move":[0,-.05,0]},"Waist":[2,0,0],"Neck":[6,-8,0],"LeftShoulder":[62,0,-48],"LeftElbow":[34,0,0],"RightShoulder":[82,0,12],"RightElbow":[12,0,0],**legs()}),
 K(.6,"gather",{"Root":{"rot":[0,-8,0],"move":[0,-.08,0]},"Waist":[-2,-6,0],"Neck":[8,-4,0],"LeftShoulder":[74,0,-56],"LeftElbow":[26,0,0],"RightShoulder":[96,0,30],"RightElbow":[16,0,0],**legs(12,-10)}),
 K(1.4,"lift the crest",{"Root":{"rot":[-3,2,0],"move":[0,-.1,0]},"Waist":[-7,4,0],"Neck":[12,-4,0],"LeftShoulder":[122,0,-58],"LeftElbow":[28,0,0],"RightShoulder":[118,0,56],"RightElbow":[26,0,0],**legs(14,-12)}),
 K(2.5,"hold it open",{"Root":{"rot":[-3,-4,0],"move":[0,-.12,0]},"Waist":[-6,-6,0],"Neck":[12,2,0],"LeftShoulder":[112,0,-72],"LeftElbow":[36,0,0],"RightShoulder":[124,0,48],"RightElbow":[30,0,0]}),
 K(3.1,"brace",{"Root":{"rot":[4,-12,0],"move":[0,-.28,.1]},"Waist":[6,-10,0],"Neck":[4,10,0],"LeftShoulder":[100,0,-60],"LeftElbow":[58,0,0],"RightShoulder":[108,0,36],"RightElbow":[60,0,0],**legs(20,-16)}),
 K(3.55,"rip apart",{"Root":{"rot":[2,16,-6],"move":[0,-.3,0]},"Waist":[0,18,-6],"Neck":[2,-16,0],"LeftShoulder":[70,0,-96],"LeftElbow":[24,0,0],"RightShoulder":[52,0,46],"RightElbow":[34,0,0]},ease="ease-out"),
 K(4.15,"whip it up",{"Root":{"rot":[-4,-8,0],"move":[0,-.16,0]},"Waist":[-6,-10,0],"Neck":[12,6,0],"LeftShoulder":[34,0,-58],"LeftElbow":[36,0,0],"RightShoulder":[138,0,22],"RightElbow":[14,0,0],**legs(12,-12)}),
 K(4.55,"point",{"Root":{"rot":[0,-14,0],"move":[0,-.14,0]},"Waist":[0,-12,0],"Neck":[4,18,0],"LeftShoulder":[22,0,-52],"LeftElbow":[46,0,0],"RightShoulder":[92,0,16],"RightElbow":[6,0,0]}),
 K(5.22,"still pointing",{"Root":{"rot":[0,-14,0],"move":[0,-.14,0]},"Waist":[0,-12,0],"Neck":[4,18,0],"LeftShoulder":[22,0,-52],"LeftElbow":[46,0,0],"RightShoulder":[92,0,16],"RightElbow":[6,0,0]}),
 K(5.42,"hit by the light",{"Root":{"rot":[-8,-10,0],"move":[0,-.34,.5]},"Waist":[-8,-6,0],"Neck":[-6,10,0],"LeftShoulder":[46,0,-66],"LeftElbow":[58,0,0],"RightShoulder":[74,0,34],"RightElbow":[40,0,0],**legs(24,-14)},ease="ease-out"),
 K(6.2,"stand in it",{"Root":{"rot":[0,-4,0],"move":[0,-.12,.3]},"Waist":[2,0,0],"Neck":[8,2,0],"LeftShoulder":[26,0,-50],"LeftElbow":[30,0,0],"RightShoulder":[48,0,38],"RightElbow":[26,0,0],**legs(10,-10)}),
 K(8.2,"lower the arms",{"Root":{"rot":[0,0,0],"move":[0,-.06,.3]},"Waist":[2,0,0],"Neck":[4,0,0],"LeftShoulder":[8,0,-16],"LeftElbow":[14,0,0],"RightShoulder":[12,0,16],"RightElbow":[14,0,0],**legs(6,-6)})]})
