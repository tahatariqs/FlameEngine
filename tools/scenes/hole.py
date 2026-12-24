from lib import *
O=json.load(open(ROOT/'black-hole'/'effect.json')); old={l['id']:l for l in O['layers']}
f=Fx(id="black-hole-dusk",title="Black hole, full eight second take at dusk",seed=O['seed'],durationSeconds=8.0,anchor="center",
 request={"prompt":"The existing black hole at its own full length: before state, birth, a long orbit with weight, collapse, a held point, and a release that breaks the floor. Caster at the side, dusk, broken tiles.","traits":["true black middle against a lit sky","painted band that shears","uneven front instead of two clean rings"],"keep":["Release at 6.50 s","Blue and violet identity","The tilted ring"]},
 scene={"firstShape":"Dust turning round and a loose stone tipping","anticipation":"Dust, then stones, then a slab join the orbit","mainImpact":"release","quietBefore":"0.3 s of a tiny point with nothing moving","aftermath":"Dust rolls out, chips fall, cracks cool"},
 bindings=O['bindings']+[bind("slab","prop","The heaviest tile",parent="center",offset=[7.5,-6.6,5.5],rotation=[0,24,0],allowDrive=True)],
 assets=[*BASE,tex("disk","accretion-disk",1024),tex("rim","rim-ring",512,width=.014,roughness=1),tex("cracks","crack-web",512),tex("puff","soft-dust",256),tex("wisp","nebula-wisp",256),tex("flow","flow-light",512,lines=34),tex("paint","brush-swoosh",1024,cool=1,bristles=90),tex("arc","crescent-slash",512),tex("halo","radial-glow",256),
  mesh("rock","rock"),mesh("tile","broken-slab",thickness=.22,length=1.3,cuts=8),mesh("chunk","broken-slab",thickness=.55,length=1.0,cuts=9),mesh("band","flare-ring",base=.50,curve=.8,uneven=.9,tiles=2,around=96),mesh("band-in","flare-ring",base=.66,curve=1.6,uneven=.7,tiles=3,around=96),mesh("front","flare-ring",base=.80,curve=1.8,uneven=1,tiles=3,around=96),mesh("pillar","ruined-arch"),plume("dust-fire","dust")],
 markers=O['markers'])
A=f.add; T=[16,0,-13]
def keep(id,**k):
    l={**old[id],**k}; l.pop('preset',None) if k.get('nopreset') else None; l.pop('nopreset',None); f.e['layers'].append(l)
# before: dust turns round, a loose stone tips
keep("ground-dust",rate=[["crease",0],["crease+0.3",26],["orbit",40],["collapse",14]],color="#A493B8")
f.stream("drawn-dust","center","crease","still",[["crease",10],["fissures",46],["orbit",80],["collapse",150],["still-0.4",60],["still",0]],[.8,1.3],[6,9],[[0,.10],[.3,.34],[1,.05]],[[0,"#8E7BB4"],[.6,"#A9C4F2"],[1,"#E6F2FF"]],1.5,spread=(6,6),emitter={"shape":"Disc","size":[30,1,30],"surface":False},offset=[0,-6.6,0],acceleration=[0,4.5,0])
A("tipping","orbit","center","crease","open+0.4",asset="chunk",material="Slate",count=9,radiusRange=[6,14],sizeRange=[.4,1.3],groundDrop=-6.7,groundSpread=2,lift=[["crease+0.2",0],["fissures",.05],["open+0.4",.30]],angle=[["crease",0],["open+0.4",16]],tumble=[10,70],tint=["#4B4560","#5C5474","#39344C"],delayRange=[0,.5])
keep("hand-thread",width=[["crease",.05],["fissures",.09],["open",.12]],roughness=.22,segments=18)
A("crescent","card","center","crease+0.15","open+0.3",asset="arc",blend="additive",rotation=[74,0,-13],size=[["crease+0.15",[1,.4]],["fissures",[8,3]],["open",[13,5]],["open+0.3",[17,2]]],opacity=[["crease+0.15",0],["fissures",.9],["open",1],["open+0.3",0]],color="#B79BFF",brightness=1.9,importance=6)
keep("fissure-web",size=[["fissures",[2,2],"expo-out"],["open",[15,15]],["open+0.6",[19,19]]],brightness=1.7,rotation=[60,0,-13])
A("pinched","orbit","center","fissures","open+0.3",asset="tile",material="Neon",count=16,radiusRange=[4,9],heightJitter=3,sizeRange=[.08,.3],radius=[["fissures",1.1],["open+0.3",.12]],angle=[["fissures",0],["open+0.3",150]],opacity=[["fissures",0],["fissures+0.2",1],["open+0.3",0]],color="#B9A0FF")
# the body
A("core","shape","center","fissures+0.3","release+0.06",shape="Ball",material="Neon",size=old["core"]["size"],color="#000000",brightness=0,importance=10)
keep("rim",brightness=1.25,opacity=[["open+0.05",0],["open+0.4",.8],["release",.9]],color=[["open","#B8C8FF"],["orbit","#A9DCFF"],["release","#E8F4FF"]])
A("rim-lens","card","center","open+0.2","still",asset="arc",blend="additive",faceCamera=True,size=[["open+0.2",[4,3]],["open+0.6",[13.4,7.6]],["collapse",[13.4,7.6],"ease-in-out"],["still",[2.6,1.6]]],spin=[["open+0.2",10],["collapse",-24],["still",-60]],opacity=[["open+0.2",0],["orbit",.55],["still",0]],color="#7FC4FF",brightness=1.1,zOffset=.2)
keep("disk",brightness=[["open",.7],["orbit",.85],["forks",1.15],["collapse",1.7],["still",2.6]],opacity=[["open+0.2",0],["orbit",.7],["forks",.9],["still-0.06",1],["still+0.05",0]])
keep("disk-inner",brightness=1.5)
A("shear-band","shape","center","open+0.4","still",asset="band",skin="flow",blend="additive",material="Neon",rotation=T,offset=[0,-.2,0],size=[["open+0.4",[12,1.2,12]],["orbit",[23,3.4,23]],["forks",[29,4.6,29]],["collapse-0.2",[31,5.4,31],"ease-in-out"],["still",[2.6,.5,2.6]]],spin=[["open+0.4",0,"linear"],["forks",190],["collapse",330,"linear"],["still",690]],scroll=[["open+0.4",[0,0],"linear"],["collapse",[2.6,0],"linear"],["still",[4.2,0]]],opacity=[["open+0.4",0],["orbit",.55],["forks",.8],["still-0.1",.9],["still",0]],color=[["open","#5B49D8"],["forks","#6B6BFF"],["still","#CFE0FF"]],brightness=1.35,importance=8)
A("painted-band","shape","center","orbit-0.2","still",asset="band-in",skin="paint",blend="additive",material="Neon",rotation=[19,0,-11],size=[["orbit-0.2",[13,1,13]],["forks",[20,2.6,20]],["collapse-0.1",[21,3.0,21],"ease-in-out"],["still",[2.2,.4,2.2]]],spin=[["orbit-0.2",30,"linear"],["forks",460],["collapse",760,"linear"],["still",1290]],opacity=[["orbit-0.2",0],["orbit+0.5",.7],["collapse",.9],["still",0]],color=[["orbit","#6FC2FF"],["collapse","#A8DCFF"]],brightness=1.3,importance=7)
keep("wisps",material="Neon",count=26)
keep("stones",asset="chunk",variants=["tile","rock"],keepShape=True,count=30,sizeRange=[.4,2.3],tint=["#4A4866","#38365A","#5E5A82"])
A("slab-path","path","slab","orbit-0.4","still",face=False,keys=[["orbit-0.4",[0,0,0]],["orbit+0.4",[-.5,1.0,-.6]],["orbit+1.1",[1.5,3.6,-6]],["forks-0.3",[-5,7.6,-15.5]],["forks+0.2",[-13.5,9.0,-13]],["forks+0.6",[-16.5,7.4,-4.5]],["collapse-0.05",[-12.5,4.4,1.8]],["collapse+0.22",[-6.4,3.0,1.6]],["still-0.12",[-7.0,6.5,-5.2]],["still",[-7.5,6.6,-5.5]]],turn=[["orbit-0.4",[0,0,0]],["orbit+0.4",[14,0,-20]],["forks",[70,90,-50]],["collapse",[160,210,40]],["still",[320,400,120]]])
A("slab","shape","slab","crease","still",asset="tile",material="Slate",size=[["crease",[4.4,4.4,4.4]],["collapse+0.1",[4.4,4.4,4.4]],["still",[.3,.3,.3]]],color="#575272",importance=8)
keep("infall",brightness=1.6)
keep("forks-a",segments=20,roughness=.34,branches=4,strands=2,width=[["forks",.16],["collapse",.22]],haloWidth=6)
A("last-fork","bolt","center","collapse+0.2","still",rotation=T,to=[0,0,0],fromRadius=8,strands=1,segments=18,roughness=.34,branches=4,width=.13,haloWidth=7,haloOpacity=.4,color="#EFE4FF",haloColor="#8A4DFF",restrikeRate=9,flash=True)
keep("darken",brightness=[["orbit",0],["forks",-.015],["still",-.03],["release",-.03],["release+0.06",.03],["release+0.35",0]],contrast=[["orbit",0],["forks",.03],["release",.05],["release+0.35",0]])
f.glow("tiny-point","center","still-0.1","release+0.05",[["still-0.1",1],["still+0.05",3.6],["release-0.05",2.8],["release+0.05",12]],[["still-0.1",0],["still+0.05",.9],["release",1]],"#D9E8FF",1.8,"glint",zOffset=2)
keep("core-light",brightness=[["open",0],["orbit",2.0],["collapse",3.6],["still",.7],["release-0.02",.6],["release+0.04",13,"ease-out"],["cool+0.4",0]])
f.light("floor-light","center","orbit","release",[["orbit",0],["forks",1.6],["still",.3],["release",.2]],26,"#6A78FF",offset=[0,-3.5,3])
# release: a broken front, then the pieces that catch up
f.glow("heart","center","release",.42,[[0,3],[.08,26],[.42,34]],[[0,1],[.12,.8],[.42,0]],[[0,"#FFFFFF"],[.42,"#7F74FF"]],1.7,flash=True,zOffset=2)
f.glow("heart-star","center","release",.24,[[0,6],[.06,44],[.24,20]],[[0,1],[.24,0]],"#EAF2FF",2.0,"glint",flash=True,zOffset=3)
keep("shock-disk",size=[[0,[3,3],"expo-out"],[.75,[44,44]]],opacity=[[0,.8],[.2,.34],[.55,0]],brightness=1.5)
for i,(rot,s,c) in enumerate((([84,0,-20],40,"#CFE6FF"),([70,64,24],34,"#9A8BFF"),([62,-70,-38],46,"#8CC4FF"))):
    A(f"broken-front-{i+1}","card","center",f"release+{.015*i}",.5,asset="arc",blend="additive",rotation=rot,size=[[0,[4,2]],[.12,[s*.7,s*.24],"ease-out"],[.5,[s*1.5,s*.34]]],spin=[[0,0],[.5,26-18*i]],opacity=[[0,1],[.2,.8],[.5,0]],color=c,brightness=2.4,flash=True,importance=7)
A("front-sheet","shape","center","release+0.03",.95,asset="front",skin="flow",blend="additive",material="Neon",offset=[0,-6.9,0],size=[[0,[8,2,8]],[.28,[40,9,40],"ease-out"],[.95,[72,4,72]]],spin=[[0,0],[.95,24]],opacity=[[0,0],[.05,.9],[.5,.45],[.95,0]],color=[[0,"#E8F0FF"],[.3,"#8E86FF"],[.95,"#4A3AA8"]],brightness=1.5,importance=7)
A("front-floor","card","center","release+0.05",.7,asset="rim",blend="additive",offset=[0,-6.84,0],size=[[0,[8,8],"expo-out"],[.7,[62,62]]],opacity=[[0,.45],[.7,0]],color="#7E92FF",brightness=1.3)
keep("ground-cracks",size=[["release",[10,10],"expo-out"],["release+0.3",[38,38]]],brightness=[["release",2.4],["cool",1.6],["clear-0.1",.4]])
f.rays("spray","center","release",80,[.3,.65],[40,90],[[0,1.4],[.3,4.4],[1,.4]],[[0,"#FFFFFF"],[.4,"#9AD8FF"],[1,"#7A5CFF"]],2.6)
def puff(i,off,t,n,size,sp,col,br,ext,emit=.12): f.smoke(i,"center",f"release+{t}",n,[1.1,1.1],sp,size,col,br,[[0,0],[.06,.95],[.45,.8],[.8,.35],[1,0]],"dust-fire",emit,offset=off,emitter={"shape":"Box","size":ext},acceleration=[0,-2,0],drag=1.9)
for l in (("dust-left",[-9,-3.8,-1],.08,4,[[0,4],[.15,12],[1,19]],[10,20],"#C3B2EA",.9,[8,2,8]),("dust-right",[9,-3.8,-1],.11,4,[[0,4],[.15,12],[1,19]],[10,20],"#C3B2EA",.9,[8,2,8]),("dust-back",[0,-2.6,-9],.10,5,[[0,5],[.15,14],[1,23]],[6,14],"#9A8AD0",.8,[22,3,4]),("dust-heart",[0,-1,0],.03,3,[[0,4],[.12,14],[1,18]],[3,8],"#DCE6FF",1.5,[4,2,4])):
    f.smoke(l[0],"center",f"release+{l[2]}",l[3],1.25,l[5],l[4],l[6],l[7],[[0,0],[.06,.95],[.45,.8],[.8,.35],[1,0]],"dust-fire",.12,offset=l[1],emitter={"shape":"Box","size":l[8]},acceleration=[0,-2,0],drag=1.9)
keep("fragments",asset="chunk",variants=["tile","rock"],keepShape=True,count=54,sizeRange=[.35,2.6],speed=[18,54],offset=[0,-3,0],originRadius=5,lifetimeSeconds=[1.0,1.4],tint=["#3A3652","#2A2740","#565078"])
A("lifted-tiles","debris","center","release+0.10",None,asset="tile",variants=["chunk"],material="Slate",count=22,sizeRange=[1.6,3.6],originRadius=15,speed=[9,20],spreadDegrees=40,direction=[0,1,0],offset=[0,-6.5,0],gravity=36,drag=.3,floor=-.3,spin=[40,200],lifetimeSeconds=[1.1,1.4],fadeFraction=.12,tint=["#4C4764","#3B3750","#5E587A"],importance=7)
A("near-tiles","debris","center","release+0.05",None,asset="tile",material="Slate",count=4,sizeRange=[1.0,1.9],originRadius=3,speed=[34,46],spreadDegrees=16,direction=[.62,.18,1],offset=[0,-3,4],gravity=9,spin=[60,260],lifetimeSeconds=[1.0,1.2],tint=["#1E1B30","#2A2640"],importance=6)
keep("embers",count=60,size=[[0,.34],[1,.05]])
f.stream("settling","center","release+0.2","clear-0.15",[["release+0.2",120],["cool",60],["clear-0.15",6]],[.7,1.3],[.5,4],[[0,.06],[.3,.30],[1,.04]],[[0,"#CFE0FF"],[1,"#7A5CFF"]],2.0,emitter={"shape":"Box","size":[44,6,34]},offset=[0,-3.5,2],acceleration=[0,-3.5,0])
f.add("roll-out","burst","center","release+0.2",None,asset="puff",count=26,lifetimeSeconds=[.9,1.25],speed=[14,30],spreadDegrees=[180,6],drag=2.2,acceleration=[0,.6,0],size=[[0,3],[.4,8],[1,12]],opacity=[[0,0],[.15,.40],[.6,.22],[1,0]],color=[[0,"#B9A8DC"],[1,"#5B5288"]],rotationDegrees=[-180,180],rotationSpeed=[-20,20],lightEmission=.1,lightInfluence=0,brightness=.9,offset=[0,-5.6,0],emitter={"shape":"Cylinder","size":[14,1,14],"surface":True})
f.light("crack-light","center","release+0.1","clear",[["release+0.1",5],["cool",2.4],["clear",0]],40,[["release","#A9B6FF"],["clear","#5A3CC0"]],offset=[0,-5,2])
A("brace","pose","caster","crease",clip="hole-cast",importance=8)
A("shot","camera","center","crease","clear",modes=["cinematic"],
 position=[["crease",[14.5,.4,32]],["open",[14,.6,33]],["orbit",[13,1.2,34.5],"smooth"],["forks",[11.0,1.8,37.5]],["collapse",[10.4,1.9,37.5]],["still",[10.2,1.6,36.5]],["release",[10.2,1.6,36.3]],["release+0.25",[11.0,2.6,40],"expo-out"],["cool",[11.4,2.6,40]],["clear",[13.5,1.0,34]]],
 lookAt=[["crease",[3.4,-1.6,4]],["open",[2.6,-.9,2]],["orbit",[1.6,-.5,0]],["forks",[1.4,-1.2,0]],["still",[1.2,-1.4,0]],["release",[1.2,-1.4,0]],["cool",[1.4,-1.2,0]],["clear",[3.0,-1.4,3]]],
 fov=[["crease",50],["orbit",50],["forks",49],["collapse",47,"ease-in"],["still",44],["release",44],["release+0.12",56,"ease-out"],["cool",52],["clear",50]],weight=[["crease",1],["cool+0.2",1],["clear",0]],shake=[["collapse",0],["still-0.1",.10],["still",0],["release-0.01",0],["release+0.02",.65,"ease-out"],["cool",0]])
f.e["quality"]={"low":{"stones":{"count":14},"wisps":{"count":10},"painted-band":{"enabled":False},"drawn-dust":{"rate":24},"dust-back":{"enabled":False},"fragments":{"count":18},"lifted-tiles":{"count":8},"near-tiles":{"enabled":False},"broken-front-3":{"enabled":False},"settling":{"rate":20},"rim-lens":{"enabled":False},"pinched":{"enabled":False},"roll-out":{"count":10},"spray":{"count":26}}}
import random; R=random.Random(4)
tiles=[{"asset":R.choice(["tile","chunk"]),"position":[round(x,1),R.choice([-.1,.05,.25]),round(z,1)],"rotation":[R.randint(-12,16),R.randint(0,360),R.randint(-14,14)],"scale":round(R.uniform(1.4,4.4),1),"color":R.choice(["#4A4562","#3B3750","#575170"]),"material":"Slate"} for x,z in ((R.uniform(-30,30),R.uniform(-52,-8)) for _ in range(26)) if abs(x)>5 or z<-30]
f.e["preview"]={"stage":"dusk","times":[.4,1.2,1.7,2.2,3.2,4.2,5.0,5.6,6.0,6.35,6.55,6.7,6.9,7.3,7.8],"in":0,"out":8.0,
 "set":{"sky":{"top":"#161B46","horizon":"#B0708C","ground":"#1A1730","stars":.45,"glow":.55,"clouds":{"cover":.46,"color":"#2C2A56","light":"#D08AA8","speed":.02,"scale":.8}},"fog":{"color":"#6A5080","density":.0020},"key":{"dir":[.55,.42,-.7],"color":"#FFB39A","strength":[[0,.85],[2.5,.8],[5.5,.42],[6.45,.34],[6.6,.7],[8,.85]]},"fill":{"sky":"#4A4C8C","ground":"#241F3A","strength":[[0,1],[2.5,.95],[5.5,.55],[6.45,.5],[6.7,.8],[8,1]]},"rim":{"dir":[-.6,.4,-.9],"color":"#7FA6FF","strength":1.0},
  "floor":{"kind":"tiles","color":"#37334B","color2":"#443F5A","tile":4.2,"reflect":.16,"gloss":.35},"bloom":{"strength":.11,"threshold":1.0},"vignette":.2,"far":900,"env":.6},
 "bindings":{"center":{"position":[0,7,-20]},"hand":{"joint":"LeftWrist","offset":[0,-.15,0]}},"character":{"position":[0,0,0],"rotation":[0,-6,0],"colors":{"head":"#E7C39A","arms":"#B9464E","hands":"#E7C39A","torso":"#C8505A","legs":"#2C2F45"}},
 "props":[*tiles,{"asset":"pillar","position":[-26,0,-70],"rotation":[0,18,0],"scale":1.9,"color":"#4A4468","material":"Slate"},{"asset":"pillar","position":[24,0,-96],"rotation":[0,-24,0],"scale":2.6,"color":"#4A4468","material":"Slate"},{"position":[-15,4.5,-44],"size":[3.4,9,3.4],"rotation":[0,20,0],"color":"#474160","material":"Slate"},{"position":[19,3,-40],"size":[3.2,6,3.2],"rotation":[4,-14,3],"color":"#474160","material":"Slate"},{"position":[13,.9,-34],"size":[3,1.8,7],"rotation":[0,58,6],"color":"#474160","material":"Slate"}],
 "views":O["preview"]["views"]}
f.save()
clip({"id":"hole-cast","title":"Reach, brace against the pull, take the blast, recover","rig":"r15","durationSeconds":7.9,"keys":[
 K(0,"reach",{**body(-4,8,0,.10,0,-6,6,8,-4),**arms([96,0,-18],10,[8,0,24],22),**legs(12,-12)}),
 K(.8,"hold it open",{**body(-8,14,0,.18,0,-8,8,14,-10),**arms([106,0,-14],8,[20,0,34],36),**legs(18,-16,-14)}),
 K(1.6,"feel the pull",{**body(4,8,0,.30,.2,2,6,4,-6),**arms([98,0,-20],16,[34,0,38],58),**legs(26,-20,-26)}),
 K(2.6,"lean away",{**body(14,6,2,.44,.5,10,4,-10,-4),**arms([92,0,-26],24,[42,0,44],64),**legs(38,-22,-38)}),
 K(4.5,"dig in",{**body(19,4,-2,.56,.6,14,2,-16,-2),**arms([90,0,-32],34,[50,0,48],72),**legs(44,-26,-46)}),
 K(5.5,"slipping",{**body(8,-4,3,.60,.1,6,-4,-6,4),**arms([102,0,-26],20,[60,0,42],64),**legs(42,-32,-50)}),
 K(6.2,"held still",{**body(4,-2,0,.52,0,4,-2,-2,2),**arms([108,0,-20],14,[54,0,40],60),**legs(38,-30,-44)}),
 K(6.49,"held still",{**body(4,-2,0,.52,0,4,-2,-2,2),**arms([108,0,-20],14,[54,0,40],60),**legs(38,-30,-44)}),
 K(6.62,"absorb it",{**body(24,-14,0,.74,1.5,18,-10,-30,10),**arms([84,0,-8],104,[92,0,8],108),**legs(56,-34,-58)},ease="ease-out"),
 K(7.2,"slide to a stop",{**body(14,-10,0,.54,1.9,10,-6,-14,6),**arms([58,0,-14],78,[58,0,14],80),**legs(40,-26,-42)}),
 K(7.85,"lower the guard",{**body(2,-2,0,.18,1.9,2,-2,2,2),**arms([18,0,-18],26,[16,0,18],24),**legs(14,-12,-14)})]})
