from lib import *
f=Fx(id="gilded-verdict",title="An emerald tower shrinks to a point and bursts",seed=4418,durationSeconds=5.0,
 request={"prompt":"Deep cut emerald and warm gold ribbons: inside the stones, a tall crystal with gold loops, a collapse to a pinpoint, a spinning gold nucleus, a compact green form that throws its shell open over gold rings.","traits":["facets with dark interiors and broken bevels","gold ribbons pass behind and in front","tiny point before the release","many solid emeralds of varied size"],"keep":["The near-empty pinpoint moment","The green afterglow over gold bands"]},
 scene={"firstShape":"Close cut stones around a pale figure","anticipation":"A tower wound in gold collapses to one bright point","mainImpact":"burst","quietBefore":"A single gold spark in a dark room","aftermath":"Chips drift above concentric gold rings"},
 bindings=[bind("root","transform","Floor below the crystal",required=True),bind("heart","transform","Centre of the point and the burst",parent="root",offset=[0,5.2,0]),bind("inside","transform","The opening close-up's place inside the stones",parent="root",offset=[60,8,0]),bind("character","rig","Caster")],
 assets=[*BASE,tex("facet","gem-facet",1024),tex("gold-brush","brush-swoosh",1024,cool=0,bristles=80),tex("ring","rim-ring",512,width=.05,roughness=.7),tex("thin-ring","rim-ring",512,width=.014,roughness=.3),
  mesh("tower","gem-cluster",height=15.5,radius=3.9,count=30),mesh("gem-a","gem",height=2.6,radius=.74,sides=6),mesh("gem-b","gem",height=1.7,radius=.72,sides=5),mesh("gem-c","gem",height=3.4,radius=.62,sides=7),
  {**mesh("shell","split-solid",solid="gem",radius=3.1,normalX=.3,normalY=.9,normalZ=.3,upperCells=16,lowerCells=16)},
  mesh("coil","helix-band",turns=2.35,rise=1,width=.075,taper=.25,leanDegrees=10),mesh("loop","helix-band",turns=.86,rise=.06,width=.085,leanDegrees=24),mesh("band","helix-band",turns=.94,rise=.0,width=.06,leanDegrees=72)],
 markers=[{"id":"inside","time":0},{"id":"tower","time":.15},{"id":"shrink","time":1.95},{"id":"point","time":2.25},{"id":"nucleus","time":2.32},{"id":"return","time":2.90},{"id":"burst","time":3.22},{"id":"wide","time":3.45},{"id":"drift","time":4.05},{"id":"clear","time":4.95}])
A=f.add
GREEN="#1FD07A"
# inside: a few frames among the stones
A("near-stones","orbit","inside","inside","tower",asset="gem-a",variants=["gem-b","gem-c"],skin="facet",material="Glass",count=26,radiusRange=[3.6,8.4],heightJitter=4.6,sizeRange=[1.0,2.4],angle=[["inside",0,"linear"],["tower",5]],tumble=[10,40],tint=["#2BE48C","#18B868","#6CF5B0"],importance=8)
for i,(o,rx,s) in enumerate((([-6,-1,-7],[10,20,38],3.4),([5.4,1.5,-8],[-14,60,-30],3.8),([0,-6,-6],[60,10,5],3.6),([-1,6.6,-9],[100,30,20],3.6))):
    A(f"wall-{i+1}","shape","inside","inside","tower",asset="gem-c",skin="facet",material="Glass",offset=o,rotation=rx,size=s,color=GREEN)
A("inside-gold","shape","inside","inside","tower",asset="loop",skin="gold-brush",blend="additive",material="Neon",offset=[0,0,-2],rotation=[64,0,-30],size=[19,16,19],spin=[["inside",0,"linear"],["tower",40]],color="#FFB62E",brightness=2.2)
f.light("inside-light","inside","inside","tower",4.2,30,"#DFFFE8",offset=[3,4,6])
# the tower: scale is the only thing that moves it
S=[["tower",1],["shrink",1],["point",.03]]
def scaled(a,b,c): return [[m,[round(a*k,3),round(b*k,3),round(c*k,3)]] for m,k in S]
up=[["tower",[0,0,0]],["shrink",[0,0,0]],["point",[0,5.0,0]]]
A("tower","shape","root","tower","point",asset="tower",skin="facet",material="Glass",size=[["tower",1,"smooth"],["shrink",1,"ease-in"],["point",.03]],move=[["tower",[0,0,0]],["shrink",[0,0,0],"ease-in"],["point",[0,5.0,0]]],spin=[["tower",0,"linear"],["shrink",16],["point",120]],color=[["tower",GREEN],["shrink","#35F09A"],["point","#C8FFE0"]],importance=10)
for i,(w,h,y,sp,tilt,op,br) in enumerate(((13.5,11.5,7.4,300,[0,0,0],1,2.3),(17,3.2,3.6,-230,[9,0,-7],.9,2.0),(11,2.4,11.4,360,[-14,0,10],.9,2.0))):
    A(f"ribbon-{i+1}","shape","root","tower","point",asset="coil" if i==0 else "loop",skin="gold-brush",blend="additive",material="Neon",rotation=tilt,size=[["tower",[w,h,w]],["shrink",[w*.96,h,w*.96],"ease-in"],["point",[.3,.3,.3]]],move=[["tower",[0,y,0]],["shrink",[0,y,0],"ease-in"],["point",[0,5.0,0]]],spin=[["tower",0,"linear"],["shrink",sp],["point",sp*1.9]],opacity=[["tower",op],["shrink",op],["point",0]],color=[["tower","#FFB02A"],["shrink","#FFC65A"]],brightness=br,importance=8)
    A(f"ribbon-core-{i+1}","shape","root","tower","point",asset="coil" if i==0 else "loop",material="Neon",rotation=tilt,size=[["tower",[w*.985,h*.99,w*.985]],["shrink",[w*.95,h*.99,w*.95],"ease-in"],["point",[.3,.3,.3]]],move=[["tower",[0,y+.1,0]],["shrink",[0,y+.1,0],"ease-in"],["point",[0,5.0,0]]],spin=[["tower",-8,"linear"],["shrink",sp-8],["point",sp*1.9]],opacity=[["tower",.30],["shrink",.30],["point",0]],color="#FF9A1A",brightness=1.0) if i<2 else None
A("base-band","shape","root","tower","point",asset="band",skin="gold-brush",blend="additive",material="Neon",offset=[0,.25,0],size=[["tower",[19,3,19]],["shrink",[19,3,19],"ease-in"],["point",[.5,.3,.5]]],spin=[["tower",0,"linear"],["point",150]],color="#FFB637",brightness=2.6)
A("base-ring","card","root","tower","point",asset="ring",blend="additive",offset=[0,.14,0],size=[["tower",21],["shrink",21,"ease-in"],["point",1]],spin=[["tower",0,"linear"],["point",70]],opacity=[["tower",1],["point",0]],color="#FFC24A",brightness=2.4)
A("base-fill","card","root","tower","point",asset="glow",blend="additive",offset=[0,.1,0],size=[["tower",24],["shrink",24],["point",2]],opacity=[["tower",.65],["point",0]],color="#FF9E24",brightness=.9)
f.stream("corner-glints","root","tower","shrink",12,[.18,.42],[0,.2],[[0,.2],[.35,2.4],[1,.1]],"#EFFFF4",3,"glint",emitter={"shape":"Box","size":[6,13,5]},offset=[0,7.2,1.5])
f.stream("gold-motes","root","tower","shrink",34,[.6,1.3],[.6,3],[[0,.05],[.3,.24],[1,.03]],[[0,"#FFF2C0"],[1,"#FF9A20"]],2.6,emitter={"shape":"Box","size":[15,12,12]},offset=[0,6,0],acceleration=[0,1.5,0])
f.light("tower-light","root","tower","point",[["tower",4.2],["shrink",4.2],["point",.6]],44,[["tower","#D8FFD8"],["shrink","#FFDFA0"]],offset=[-7,10,13])
f.light("tower-gold","root","tower","point",[["tower",3.0],["point",.2]],24,"#FFA72E",offset=[0,2.5,8])
f.light("tower-back","root","tower","point",[["tower",3.2],["point",0]],30,"#3CFFA0",offset=[5,8,-9])
# one tiny point, then a nucleus
f.glow("pinpoint","heart","shrink+0.18","nucleus+0.14",[["shrink+0.18",6],["point",1.7],["nucleus+0.14",2.2]],[["shrink+0.18",0],["point",1]],"#FFCF6A",2.4)
f.glow("pinpoint-star","heart","shrink+0.2","nucleus+0.14",[["shrink+0.2",1],["point",4.4],["nucleus+0.14",3.4]],[["shrink+0.2",0],["point",1]],"#FFE9B0",2.4,"glint")
f.glow("nucleus-core","heart","nucleus","return",[["nucleus",1.4],["nucleus+0.2",4.6],["return",7.5]],[["nucleus",0],["nucleus+0.1",1]],[["nucleus","#FFDD86"],["return","#FFFBE8"]],2.2)
A("nucleus-ball","shape","heart","nucleus","return",shape="Ball",material="Neon",size=[["nucleus",.3],["nucleus+0.2",1.1],["return",2.0]],color="#FFF6DA",brightness=2)
f.glow("nucleus-rays","heart","nucleus","return",[["nucleus",2],["nucleus+0.25",17],["return",24]],[["nucleus",0],["nucleus+0.15",.9],["return",1]],"#FFC64A",1.8,"glint",spin=[["nucleus",38,"linear"],["return",52]])
for i,(rx,s,sp) in enumerate((([82,10,0],4.6,300),([58,40,12],5.6,-260),([100,-34,30],5.1,340),([20,70,64],6.2,-220))):
    A(f"ellipse-{i+1}","shape","heart","nucleus","return",asset="band" if i%2 else "loop",skin="gold-brush",blend="additive",material="Neon",rotation=rx,size=[["nucleus",.4],["nucleus+0.2",[s,1.4,s]],["return",[s*1.25,1.7,s*1.25]]],spinAxis=[.35,1,.2],spin=[["nucleus",i*70,"linear"],["return",i*70+sp]],opacity=[["nucleus",0],["nucleus+0.12",1]],color="#FFC23C",brightness=2.6)
f.light("nucleus-light","heart","point","return",[["point",.5],["nucleus+0.2",3.4],["return",5]],26,"#FFC65A",offset=[0,0,3])
# compact form: the stone comes back around the heat and fails
A("shell","fracture","heart","return",None,asset="shell",skin="facet",seamSkin="facet",material="Glass",color=[["return","#8CFFC0"],["burst",GREEN]],seamColor=[["return","#E8FFE8"],["wide","#5CF0A0"]],seamGlow=[["return",2.4],["burst",3.2],["drift",.8]],holdSeconds=.28,crackSeconds=.09,secondaryDelaySeconds=.02,separate=7,speed=[13,30],outward=1,gravity=6,drag=.55,spin=[90,420],lifetimeSeconds=[1.0,1.35],fadeFraction=.25,scale=1.0,importance=10)
f.glow("shell-heat","heart","return","burst+0.3",[["return",8],["burst",15],["burst+0.3",24]],[["return",.7],["burst",1],["burst+0.3",0]],[["return","#D8FFC8"],["burst","#EFFFE0"]],1.7,zOffset=5)
A("shell-base","shape","root","return","burst+0.2",asset="band",skin="gold-brush",blend="additive",material="Neon",offset=[0,2.6,0],size=[["return",[2,3,2]],["return+0.15",[8.5,3,8.5]],["burst",[10,3,10]],["burst+0.2",[20,3,20]]],spin=[["return",0,"linear"],["burst+0.2",200]],opacity=[["return",0],["return+0.08",1],["burst",1],["burst+0.2",0]],color="#FFB62E",brightness=2.6)
A("shell-core","shape","heart","return","wide",shape="Ball",material="Neon",size=[["return",3.4],["burst",4.4],["wide",.2]],color=[["return","#C6FFB4"],["burst","#FFFFFF"]],brightness=1.6)
f.rays("shell-rays","heart","burst-0.03",44,[.2,.5],[26,64],[[0,1],[.3,4],[1,1]],[[0,"#FFFFFF"],[.4,"#9CFFB8"],[1,"#1FB060"]],3)
A("gems-wide","debris","heart","burst",None,asset="gem-a",variants=["gem-b","gem-c"],skin="facet",material="Glass",count=78,sizeRange=[.3,2.0],originRadius=2.2,speed=[9,34],spreadDegrees=100,direction=[0,.35,.1],gravity=7,drag=1.1,spin=[50,460],lifetimeSeconds=[1.6,1.75],fadeFraction=.1,tint=["#2BE48C","#12A85C","#79F7B6"],importance=9)
A("gems-near","debris","heart","burst+0.03",None,asset="gem-b",variants=["gem-c","gem-a"],skin="facet",material="Glass",count=9,sizeRange=[1.3,2.3],originRadius=1.5,speed=[25,38],spreadDegrees=34,direction=[-.30,.04,1],gravity=3,drag=.35,spin=[30,130],lifetimeSeconds=[1.0,1.2],fadeFraction=.1,tint=["#1FD07A","#46EC9A"],importance=9)
A("chips-hang","orbit","heart","burst+0.05","clear",asset="gem-b",variants=["gem-a"],skin="facet",material="Glass",count=80,radiusRange=[4,21],heightJitter=6.5,sizeRange=[.10,.5],radius=[["burst+0.05",.1],["wide+0.2",.8,"ease-out"],["clear",1.02]],angle=[["burst",0],["wide+0.2",40,"ease-out"],["clear",58]],tumble=[40,190],tint=["#2BE48C","#8CFFC4","#12A85C"],opacity=[["clear-0.3",1],["clear",0]],offset=[0,1,0])
R=[("ring-a","ring",38,"#FFB52C",2.6,0,1.0),("ring-b","thin-ring",52,"#36F0C8",2.8,.05,.9),("ring-c","ring",24,"#FFD25A",2.6,.10,1.0),("ring-d","thin-ring",64,"#FFC040",2.4,.12,.9),("ring-e","ring",11,"#E8FF7A",2.2,.18,1.0)]
for id,a,s,c,b,d,o in R:
    A(id,"card","root",f"burst+{d}","clear",asset=a,blend="additive",offset=[0,.1+d,0],size=[[0,2],[.42,s*.86,"ease-out"],[1.7,s]],spin=[[0,0],[1.7,40]],opacity=[["burst+0.2",o],["drift",o*.85],["clear-0.25",o*.55],["clear",0]],color=c,brightness=b)
for i,(s,y,tilt,sp,c) in enumerate(((23,2.2,[5,0,-6],300,"#FFB02A"),(31,4.6,[-9,0,8],-240,"#FFC24A"),(27,3.2,[8,0,4],260,"#2CE8C0"))):
    A(f"flying-band-{i+1}","shape","root","burst","drift+0.35",asset="loop",skin="gold-brush",blend="additive",material="Neon",rotation=tilt,offset=[0,y,0],size=[["burst",[3,2,3]],["wide+0.15",[s*.85,7,s*.85],"ease-out"],["drift+0.35",[s*1.15,6,s*1.15]]],spin=[["burst",0],["wide+0.15",sp*.6,"ease-out"],["drift+0.35",sp]],opacity=[["burst",.0],["burst+0.08",.95],["drift",.6],["drift+0.35",0]],color=c,brightness=2.1)
f.glow("afterglow","heart","burst+0.1","clear",[["burst+0.1",20],["drift",24],["clear",22]],[["burst+0.1",.9],["drift",.7],["clear-0.2",.45],["clear",0]],[["burst+0.1","#D8FF9C"],["drift","#46D85A"]],.85)
A("floor-glow","card","root","burst","clear",asset="glow",blend="additive",offset=[0,.12,0],size=[["burst",6],["wide",44],["clear",48]],opacity=[["burst",1],["drift",.8],["clear",0]],color=[["burst","#FFF0A0"],["drift","#8CE84A"]],brightness=1.1)
f.stream("late-sparks","heart","burst+0.15","clear-0.4",[["burst+0.15",120],["drift",50],["clear-0.4",12]],[.5,1.2],[1,7],[[0,.06],[.2,.26],[1,.02]],[[0,"#FFFFFF"],[.4,"#FFD45A"],[1,"#3CE07A"]],2.8,emitter={"shape":"Box","size":[24,8,18]},acceleration=[0,-1.5,0])
f.stream("late-glints","heart","wide","clear-0.3",12,[.2,.5],[0,.3],[[0,.1],[.35,1.9],[1,.1]],"#F2FFD8",2.6,"glint",emitter={"shape":"Box","size":[26,9,14]})
f.light("burst-light","heart","return","clear",[["return",2.4],["burst",9],["wide",5.5],["drift",3],["clear",.5]],50,[["return","#D8FFC0"],["burst","#EAFFC8"],["drift","#A8F060"]],offset=[0,5,8])
A("caster-pose","pose","character","inside",clip="gilded-cast",importance=8)
A("shot","camera","root","inside","clear",modes=["cinematic"],
 position=[["inside",[60.4,8.9,7.0]],["tower-0.004",[60.0,8.9,6.2],"constant"],["tower",[-.8,4.2,24.5]],["shrink",[-.2,4.6,22.8]],["point",[0,4.6,25]],["nucleus-0.004",[0,4.6,25],"constant"],["nucleus",[-1.2,4.4,17]],["return",[-.8,4.8,11.2]],["burst",[0,5.4,11.6]],["wide",[0,7.0,20]],["drift",[0,7.2,21]],["clear",[0,6.6,20]]],
 lookAt=[["inside",[60,8,0]],["tower-0.004",[60,8.1,0],"constant"],["tower",[-.8,6.6,0]],["shrink",[-.4,6.4,0]],["point",[0,5.2,0]],["nucleus-0.004",[0,5.2,0],"constant"],["nucleus",[-.6,5.1,0]],["return",[-.4,5.2,0]],["burst",[0,4.9,0]],["wide",[0,4.4,0]],["clear",[0,3.6,0]]],
 fov=[["inside",58],["tower-0.004",56,"constant"],["tower",50],["nucleus-0.004",50,"constant"],["nucleus",48],["burst",50],["wide",56],["clear",54]],roll=[["inside",-14],["tower-0.004",-10,"constant"],["tower",0]],shake=[["burst",0],["burst+0.03",.3],["drift",0]])
f.e["layers"]=[l for l in f.e["layers"] if l]
f.e["quality"]={"low":{"gems-wide":{"count":26},"gems-near":{"count":4},"chips-hang":{"count":22},"near-stones":{"count":10},"ribbon-core-1":{"enabled":False},"ribbon-core-2":{"enabled":False},"late-glints":{"enabled":False},"late-sparks":{"rate":20},"flying-band-3":{"enabled":False},"ellipse-4":{"enabled":False},"ring-d":{"enabled":False},"shell":{"pieceLimit":18}}}
f.e["preview"]={"stage":"night","times":[.05,.25,1.35,2.05,2.25,2.55,2.8,3.05,3.4,3.75,4.45],"in":0,"out":4.6,
 "set":{"sky":{"top":"#010304","horizon":"#030A0C","ground":"#010203","stars":0},"key":{"dir":[-.45,.8,.5],"color":"#D8FFE8","strength":.55},"fill":{"sky":"#123A2C","ground":"#1A1206"},"rim":{"dir":[.5,.3,-1],"color":"#4CFFB0","strength":1.0},"floor":{"kind":"mirror","color":"#020605","reflect":.5,"gloss":.85,"blur":.008,"y":0},"bloom":{"strength":.13,"threshold":.9},"vignette":.28,"far":400,"env":.75},
 "character":{"position":[-10.2,0,9.0],"yaw":-30,"colors":{"all":"#EDEFEA"}},"actors":[{"id":"inner-figure","position":[60.2,5.4,-1.6],"rotation":[12,18,-14],"scale":.95,"colors":{"all":"#DCE6E0"},"visible":[0,.15],"pose":{"LeftShoulder":[20,0,-70],"RightShoulder":[-10,0,58],"LeftHip":[24,0,-8],"RightHip":[-14,0,10],"RightKnee":[-30,0,0]}}],
 "views":{"player":{"eye":[-10,8,24],"target":[0,5,0],"fov":60},"side":{"eye":[26,7,4],"target":[0,5,0],"fov":55},"threequarter":{"eye":[18,10,18],"target":[0,5,0],"fov":55}}}
f.save()
clip({"id":"gilded-cast","title":"Raise a tower, close the fist, throw it open","rig":"r15","durationSeconds":4.8,"keys":[
 K(0,"raise",{**body(-4,0,0,.1,0,-6,0,16,0),**arms([20,0,-20],30,[146,0,14],10),**legs(12,-10)}),
 K(1.7,"hold it up",{**body(-6,4,0,.14,0,-8,4,20,0),**arms([26,0,-28],36,[160,0,10],14),**legs(14,-12)}),
 K(2.1,"close the fist",{**body(4,-6,0,.3,0,6,-6,0,4),**arms([50,0,-10],80,[86,0,-8],70),**legs(26,-20,-22)},ease="ease-in"),
 K(2.75,"hold it small",{**body(6,-8,0,.36,0,8,-8,0,6),**arms([56,0,-6],88,[90,0,-12],78),**legs(28,-22,-24)}),
 K(3.25,"throw open",{**body(-8,6,0,.12,.2,-12,6,14,0),**arms([70,0,-96],10,[92,0,92],8),**legs(16,-20)},ease="ease-out"),
 K(4.6,"settle",{**body(0,0,0,.05,.2,0,0,6,0),**arms([10,0,-18],16,[14,0,18],16),**legs(6,-6)})]})
