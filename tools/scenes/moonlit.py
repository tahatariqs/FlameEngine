from lib import *
import sys; sys.path.insert(0,'/home/user/FlameEngine/src')
import numpy as np
from flame import choreo
from flame.xform import euler_yxz
K_=2.4; L_=185; Z=-26
P=[[100,-80,Z],[84,-48,Z],[66,-16,Z],[50,5,Z],[32,18,Z],[10,27,Z],[-13,23,Z],[-31,4,Z],[-41,-20,Z],[-48,-55,Z],[-56,-95,Z]]
TABLE=choreo.bake_path(P,(0,0,-1))
TR=[[0,42],[.35,56],[.80,92],[1.15,116],[1.62,122],[1.76,128],[2.2,143],[3.0,186],[3.55,224],[4.2,276],[5.0,346],[5.45,398],[6.0,450],[6.6,490]]
TURN=[[0,[10,0,0]],[.8,[2,-4,0]],[1.15,[-4,-9,0]],[1.62,[-6,-9,0]],[1.76,[-11,-8,0]],[2.3,[6,-5,0]],[3.0,[-8,0,0]]]
JAW=[[0,6],[.42,10],[.72,46],[1.05,60],[1.55,63],[1.66,58,"ease-in"],[1.74,1],[1.86,6],[2.1,3],[2.7,8],[3.0,5]]
from flame.choreo import value
def head(t):
    s=np.interp(t,[k[0] for k in TR],[k[1] for k in TR]); p,F=choreo.path_frames(TABLE,[s]); r=np.array([np.interp(t,[k[0] for k in TURN],[k[1][i] for k in TURN]) for i in range(3)])
    return p[0],F[0]@euler_yxz(r)
f=Fx(id="moonlit-breach",title="A sea serpent takes five targets and passes under the moon",seed=1451,durationSeconds=6.6,
 request={"prompt":"Moonlit sea. A small caster calls toward a disturbance; a serpent splits the water on the right, opens around five hanging figures, snaps shut, arches over the sea with both ends in the water, and slips under by its tail.","traits":["dark back against pale belly plates","torn sheets of water, not a blast","green pulse down the throat","small caster for scale"],"keep":["Five targets countable inside the open mouth","Both water contacts alive during the arch","Two-lobed tail before it sinks"]},
 scene={"firstShape":"A dark ridge and white foam on the right","anticipation":"The jaw opens while the targets drift toward the throat","mainImpact":"bite","quietBefore":"A calm moonlit sea and one green arc","aftermath":"Foam, widening ripples and the small caster"},
 bindings=[bind("root","transform","The caster's place on the water",required=True),bind("hand","attachment","Caster's hand"),bind("rise","transform","Where the serpent leaves the water",parent="root",offset=[54,0,Z]),bind("dive","transform","Where it goes back in",parent="root",offset=[-33.5,0,Z]),bind("crest","transform","Water under the jaw",parent="root",offset=[30,0,Z+5]),
  bind("call","prop","The caster's signal",parent="root",offset=[0,0,0],allowDrive=True),bind("throat","transform","Back of the mouth",parent="serpent",offset=[0,-.4*K_,-2.2*K_]),bind("mouth","transform","Middle of the mouth",parent="serpent",offset=[0,-1.2*K_,-6*K_]),bind("eye","transform","Near eye",parent="serpent",offset=[-2.3*K_,1.6*K_,-3.2*K_]),bind("character","rig","Caster",allowDrive=True),
  *[bind(f"back-{i}","transform","A place on the body that sheds water",parent="serpent",offset=[0,-2.4*K_,d]) for i,d in enumerate((14,34,56,80,106,134))],bind("tail","transform","Tail tip",parent="serpent",offset=[0,0,L_+10])],
 assets=[*BASE,tex("haze","radial-glow",256,spread=.52),mesh("beast","leviathan",scale=K_,length=L_,rings=170,fins=12),tex("scales","hide-scales",1024,rows=11,columns=9),tex("splash","splash-sheet",1024),tex("fins","fin-membrane",512),tex("plates","belly-plates",512),tex("foam","foam-web",512),tex("ring","rim-ring",512,width=.03,roughness=1),tex("mist","soft-dust",256),tex("wake","brush-swoosh",512,cool=1),
  mesh("sheet","flare-ring",base=.34,curve=1.15,uneven=.8,tiles=2,around=96),mesh("sheet-b","flare-ring",base=.52,curve=1.3,uneven=.9,tiles=3,around=96),mesh("sheet-low","flare-ring",base=.70,curve=1.1,uneven=.8,tiles=6,around=96)],
 markers=[{"id":"calm","time":0},{"id":"stir","time":.35},{"id":"open","time":.80},{"id":"bite","time":1.70},{"id":"over","time":2.20},{"id":"dive","time":2.95},{"id":"arch","time":3.55},{"id":"tail","time":4.60},{"id":"under","time":5.42},{"id":"clear","time":6.6}])
A=f.add
A("serpent","spine","root","calm","clear-0.2",asset="beast",skin="scales",finSkin="fins",bellySkin="plates",path=P,side=[0,0,-1],length=L_,segments=60,travel=[[t,v] for t,v in TR if t<6.4],jaw=JAW,headTurn=TURN,
  roll=[[0,0],[1.6,0],[2.2,7],[3.0,0]],sway=[[0,0,"linear"],[6.4,2.6]],swayAmount=3.2,swayWaves=1.4,finLag=1.1,pulse=[[1.72,-6],[1.9,4],[3.55,96],[4.7,150]],pulseWidth=9,pulseColor="#3CFF7A",pulseStrength=[[1.60,0],[1.76,1.9],[3.9,1.5],[4.7,0]],importance=10)
# five targets: they hang on a diagonal, then slide along the mouth's own axis
start_=[np.array([1.0+3.9*i,10.4+1.15*i,Z]) for i in range(5)]
for i,p0 in enumerate(start_):
    b=f"target-{i+1}"; ks=[[0,[0,0,0]],[.35,[.1,.25,0]],[.80,[.5,.3,0]]]
    lz=(-7.3+1.30*i)*K_; ly=(-.65-.56*(-lz/K_-1.4))*K_
    for t,fz,fy in((1.0,0,0),(1.15,0,0),(1.40,.5,.2),(1.62,1.9,.9),(1.74,4.6,2.4)):
        hp,hF=head(t); q=hp+hF@np.array([0,ly+fy*K_,min(-1.5*K_,lz+fz*K_)]); ks.append([t,[round(float(x),2) for x in q-p0]])
    f.e["bindings"].append(bind(b,"prop",f"Target {i+1}",parent="root",offset=[round(float(x),2) for x in p0],allowDrive=True))
    A(b+"-pull","path",b,"calm","bite+0.04",face=False,keys=ks,turn=[[0,[0,0,-6+4*i]],[.8,[0,14,-10+5*i]],[1.74,[30,40,24-14*i]]])
    f.glow(b+"-halo",b,"calm","bite+0.02",[["calm",8.5],["open",8.5],["bite",7]],[["calm",.85],["stir",.95],["open+0.2",.7],["bite",.5]],"#22C97A",3.4,zOffset=-2)
    A(b+"-mark","highlight",b,"calm","bite+0.02",color="#010504",opacity=.86,outline="#38F29A",outlineOpacity=.9)
    f.stream(b+"-thread",b,"calm","bite",[["calm",26],["open",44],["bite",20]],[.5,.8],[.2,.6],[[0,.55],[1,.06]],"#49F0A8",4.0,offset=[0,-1.8,0],acceleration=[0,-3.4,0])
# the call: hand light, an arc, and where it lands
f.glow("hand-light","hand","calm","over",[["calm",3.4],["stir",5.0],["bite",2.8],["over",1]],[["calm",.9],["bite",.6],["over",0]],"#3CFF7E",1.8)
f.glow("hand-star","hand","calm","stir+0.35",[["calm",5],["calm+0.12",8],["stir+0.35",2]],[["calm",1],["stir+0.35",0]],"#8CFFB0",2.0,"glint")
f.light("hand-lamp","hand","calm","over",[["calm",1.1],["bite",.6],["over",0]],9,"#46FF86")
arc=[[round(t,3),[round(1.4+q*46,2),round(4.6+9.0*q*(1-q)*2.0-4.6*q,2),round(q*Z,2)],"linear"] for t,q in((.02,0),(.10,.22),(.18,.45),(.26,.68),(.34,.88),(.42,1))]
f.e["bindings"].append(bind("call-lip","prop","Edge of the signal ribbon",parent="call",offset=[0,.42,0]))
A("call-ribbon","trail","call","calm+0.03","stir+0.5",to="call-lip",trailSeconds=.42,color=[[0,"#E8FFF0"],[.3,"#63FF9C"],[1,"#1FC070"]],opacity=[[0,1],[.6,.8],[1,0]],widthScale=[[0,1.3],[1,.35]],brightness=2.2)
A("call-path","path","call","calm+0.02","open",keys=arc)
f.glow("call-head","call","calm+0.02","stir+0.14",2.6,[["calm+0.02",1],["stir+0.14",0]],"#8CFFB4",2.4)
f.stream("call-trail","call","calm+0.02","stir+0.07",400,[.28,.5],[0,.3],[[0,.85],[1,.08]],[[0,"#D8FFE4"],[.3,"#4DFF8C"],[1,"#1BB866"]],2.4)
# water
def splash(id,b,t,w,h,life,off=(0,0,0),drops=40,sheets=2,mist=9,tint="#FFFFFF",turn=0,squash=1.0):
    w,h=w*1.18,h*1.0
    for j,a in enumerate(("sheet","sheet-b")[:sheets]):
        ww,hh=w*(1 if j==0 else .72),h*(1 if j==0 else 1.35); d=.05*j
        A(f"{id}-{a}","shape",b,f"calm+{t+d}",life,asset=a,skin="splash",blend="alpha",material="Neon",offset=[off[0],off[1]-.8,off[2]],rotation=[0,turn+70*j,0],size=[[0,[ww*.34,.5,ww*.34*squash]],[life*.30,[ww*.78,hh*2,ww*.78*squash],"ease-out"],[life*.55,[ww*.96,hh*1.8,ww*.96*squash]],[life,[ww*1.22,hh*.25,ww*1.22*squash],"ease-in"]],opacity=[[0,0],[life*.08,1],[life*.72,.95],[life,0]],color=tint,brightness=1.3,spin=[[0,0],[life,14 if j else -9]],importance=8 if j==0 else 5)
    if drops:
        f.add(f"{id}-drops","burst",b,f"calm+{t+.03}",None,asset="streak",count=drops,lifetimeSeconds=[life*.5,life*1.0],speed=[h*1.6,h*4.2],spreadDegrees=[46,46],drag=.7,acceleration=[0,-h*3.4,0],size=[[0,.35],[.3,1.0],[1,.25]],opacity=[[0,1],[.7,.85],[1,0]],color=[[0,"#FFFFFF"],[.5,"#BFEFFF"],[1,"#5CB8EE"]],lightEmission=.6,lightInfluence=0,brightness=1.3,orientation="VelocityParallel",squash=1.4,offset=list(off),emitter={"shape":"Box","size":[w*.55,1,w*.4]})
    if mist:
        f.add(f"{id}-mist","burst",b,f"calm+{t+.05}",None,asset="mist",count=mist,lifetimeSeconds=[life*.9,life*1.7],speed=[h*.3,h*.9],spreadDegrees=[70,70],drag=1.6,acceleration=[-1.5,-1,0],size=[[0,w*.10],[.4,w*.34],[1,w*.52]],opacity=[[0,0],[.10,.36],[.5,.20],[1,0]],color=[[0,"#D6F4FF"],[1,"#3E86C8"]],rotationDegrees=[-180,180],lightEmission=.55,lightInfluence=0,brightness=1.0,offset=[off[0],h*.25,off[2]],emitter={"shape":"Box","size":[w*.6,1,w*.5]})
splash("ridge","rise",.36,16,5,.75,(3,0,2),26)
splash("breach","rise",.58,34,10,1.05,(-4,0,3),60)
splash("shoulder","rise",.92,34,15,1.2,(-2,0,2),60,turn=40)
splash("jaw-near","crest",.78,34,3.8,1.15,(-4,0,3),40,turn=80,squash=.5)
splash("jaw-far","crest",.98,38,8,1.1,(4,0,-10),30,turn=20,squash=.5)
splash("jaw-low","crest",1.36,34,3.6,.9,(-8,0,4),24,turn=120,squash=.5,mist=3)
splash("recoil","rise",1.70,36,13,1.15,(-5,0,3),50,turn=10)
splash("crest-fall","crest",1.76,32,7,.95,(-10,0,3),30,turn=60,squash=.55)
splash("follow","rise",2.34,28,8,1.1,(0,0,2),34,turn=50)
splash("follow-2","rise",2.95,26,8,1.0,(1,0,2),30,turn=100)
splash("nose-in","dive",2.46,22,9,.85,(3,0,2),40)
splash("dive-main","dive",2.72,40,13,1.35,(1,0,2),70,turn=30)
splash("dive-2","dive",3.30,38,8.5,1.1,(0,0,3),44,turn=80)
splash("follow-3","rise",3.52,28,10,1.1,(0,0,2),34,turn=10)
splash("dive-3","dive",3.95,30,11,1.05,(0,0,2),40,turn=130)
splash("tail-out","rise",4.22,32,15,1.2,(-2,0,2),60,turn=66)
splash("dive-4","dive",4.55,28,10,1.0,(-1,0,3),36,turn=20)
splash("tail-in","dive",5.24,44,13,1.25,(-1,0,2),80,turn=50,mist=8)
for i in range(6):
    a,bm=((.75,2.5),(1.2,2.75),(1.9,3.35),(2.25,3.9),(2.75,4.4),(3.25,4.9))[i]
    f.stream(f"shed-{i+1}",f"back-{i}",f"calm+{a}",f"calm+{bm}",[[f"calm+{a}",0],[f"calm+{round(a+.2,2)}",90],[f"calm+{bm}",20]],[.5,1.0],[.5,2.5],[[0,.5],[.3,1.3],[1,.35]],[[0,"#F2FCFF"],[.5,"#9FE2FF"],[1,"#4FA8E0"]],1.3,"streak",(30,30),space="world",emitter={"shape":"Box","size":[2,1,16]},acceleration=[0,-26,0],drag=.3,orientation="VelocityParallel",squash=1.9)
f.stream("tail-shed","tail","tail-0.3","under",[["tail-0.3",60],["tail",150],["under",40]],[.5,1.1],[1,5],[[0,.5],[.3,1.4],[1,.3]],[[0,"#F2FCFF"],[1,"#5CB8EE"]],1.3,"streak",(60,60),emitter={"shape":"Box","size":[2,18,6]},acceleration=[0,-24,0],orientation="VelocityParallel",squash=1.7)
# throat light: cyan in the open mouth, green when it swallows
f.glow("throat-cyan","throat","stir","bite+0.05",[["stir",6],["open",12],["bite",15]],[["stir",.2],["open",.75],["bite-0.4",.6],["bite+0.05",.2]],[["stir","#25CFE8"],["open+0.4","#2BE6D8"],["bite","#3CFF86"]],1.5,zOffset=-2)
f.glow("mouth-deep","mouth","open-0.1","bite+0.03",[["open-0.1",4],["open+0.3",22],["bite-0.12",20],["bite+0.03",3]],[["open-0.1",0],["open+0.25",.62],["bite-0.3",.72],["bite+0.03",.2]],[["open","#18B8DC"],["open+0.45","#1CCFC8"],["bite-0.2","#2CF07A"]],1.2,offset=[1.5,-.9*K_,1.0*K_],zOffset=-5,asset="haze")
f.light("throat-light","throat","stir","over+0.6",[["stir",1],["open",4.2],["bite",6],["over+0.6",0]],26,[["stir","#2CD6F0"],["open+0.4","#36E8CC"],["bite","#3CFF7A"]],offset=[0,-.5*K_,-2.5*K_])
f.light("mouth-light","mouth","open","bite+0.1",[["open",1.2],["bite",2.4],["bite+0.1",0]],22,[["open","#2FD8E8"],["bite","#46FF8C"]])
f.glow("eye-light","eye","open-0.1","dive",[["open-0.1",2],["open+0.2",5],["bite",7],["dive",3]],[["open-0.1",0],["open+0.2",.8],["dive",0]],[["open-0.1","#46F5E0"],["bite","#7CFF6A"]],1.6)
# foam that stays
for id,b,t,s,o in(("rise-foam","rise",.6,52,[-6,.35,2]),("dive-foam","dive",2.8,54,[0,.35,3]),("last-foam","dive",5.3,60,[0,.4,3])):
    A(id,"card",b,f"calm+{t}","clear",asset="foam",blend="alpha",offset=o,size=[[0,s*.3],[1.2,s],[2.6,s*1.2]],opacity=[[0,0],[.3,.55],[1.1,.42],[2.6,0]] if t<4 else [[0,0],[.3,.55],[1.2,.32]],color="#D6F4FF",brightness=.9)
A("caster-pose","pose","character","calm",clip="moon-cast",importance=8)
A("shot","camera","root","calm","clear",modes=["cinematic"],
 position=[["calm",[8.2,5.0,25.5]],["bite",[8.0,5.2,24.6]],["bite+0.10",[8.0,5.2,24.8]],["over+0.1",[1,8.2,56]],["dive",[-1,8.8,62]],["arch",[2.5,8.4,61]],["tail",[4,8.2,56]],["tail+0.42",[4.5,9.5,52]],["under+0.35",[5,27,36]],["clear",[4,29,33]]],
 lookAt=[["calm",[13.6,9.6,-20]],["bite",[13.0,10.2,-20]],["bite+0.10",[12.8,10.4,-20]],["over+0.1",[6,16,-26]],["dive",[4,16.5,-26]],["arch",[6,14.5,-26]],["tail",[3,13,-26]],["tail+0.42",[0,10.5,-26]],["under+0.35",[-2.5,0,-3]],["clear",[-2,0,-2]]],
 fov=[["calm",45],["bite",45],["over+0.1",46],["arch",46],["tail",48],["clear",42]],shake=[["calm",0],["open-0.2",.05],["open",.12],["bite-0.1",.06],["bite+0.03",.4],["over",.05],["dive",.16],["arch",.02],["tail",.02]],roll=[["calm",0],["bite",0],["bite+0.04",-1.4],["over",0]])
f.e["quality"]={"low":{"shed-2":{"enabled":False},"shed-4":{"enabled":False},"shed-6":{"enabled":False},"follow-2-sheet-b":{"enabled":False},"follow-3-sheet-b":{"enabled":False},"dive-3-sheet-b":{"enabled":False},"dive-4-sheet-b":{"enabled":False},"jaw-low-sheet-b":{"enabled":False},"tail-shed":{"rate":50}}}
ring=lambda x,z,t,r,g,s,sec=2.6,w=1.8,fill=.7,sq=1.0:{"at":[x,z],"from":t,"radius":r,"grow":g,"strength":s,"seconds":sec,"width":w,"fill":fill,"squash":sq}
f.e["preview"]={"stage":"night","times":[.05,.3,.55,.8,1.15,1.5,1.75,2.2,2.6,3.0,3.55,4.2,4.7,5.0,5.3,5.8],"in":0,"out":6.0,
 "set":{"sky":{"top":"#03082A","horizon":"#17357E","ground":"#020617","stars":.35,"glow":.35,"moon":{"dir":[-.335,.335,-.88],"size":10.5,"color":"#DCE8FF","brightness":1.25,"glow":"#2F5BE0"},"clouds":{"cover":.60,"color":"#0B1430","light":"#5C80D8","speed":.03,"scale":1.0}},
  "fog":{"color":"#0B1D55","density":.0016},"key":{"dir":[-.45,.62,.45],"color":"#BFD2FF","strength":.95},"fill":{"sky":"#2A468E","ground":"#0C2A52"},"rim":{"dir":[-.4,.5,-1],"color":"#6FA2FF","strength":1.1},
  "water":{"deep":"#020A24","mid":"#0A2C68","light":"#3C8BD8","foam":"#D2F0FF","height":.5,"length":30,"wind":12,"speed":.8,"phase":2.4,"y":0,"center":[0,-20],
   "rings":[ring(56,Z+1,.34,3,14,.8),ring(50,Z+2,.62,8,14,1.1,3.2),ring(28,Z+6,.8,7,10,1.0,2.2,2.2,.8,1.7),ring(24,Z+6,1.72,8,12,1.0,2.4,2.2,.8,1.7),ring(54,Z+1,1.75,8,9,1.0,2.6),ring(54,Z+1,2.9,8,8,1.0,2.4),ring(54,Z+1,4.2,7,10,1.1,2.4),ring(-32,Z+2,2.5,4,14,1.0,2.4),ring(-33,Z+2,3.0,9,12,1.2,2.8),ring(-34,Z+2,4.1,9,10,1.1,2.4),ring(-34,Z+2,5.24,6,14,1.3,3.0,2.4,1.0),ring(-34,Z+2,5.5,2,22,.7,2.6,.9,0),
            ring(0,0,0,1.0,2.2,.5,2.0,.22,.1),ring(0,0,1.9,1.0,3.2,.6,2.4,.3,.1),ring(0,0,4.2,1.0,3.2,.6,2.4,.25,0),ring(0,0,4.8,.8,3.4,.7,2.4,.25,0),ring(0,0,5.35,.6,3.4,.7,2.4,.25,0)],
   "bumps":[{"at":[58,Z],"height":[[0,1.2],[.3,4.5],[.8,3],[2,1.5],[5,0]],"width":11},{"at":[-33,Z],"height":[[2.3,0],[2.8,3.2],[4,1.5],[5.2,3],[6,0]],"width":10},{"at":[28,Z+3],"height":[[.5,0],[.95,3],[1.7,2.4],[2.6,0]],"width":13}]},
  "reflect":.5,"bloom":{"strength":.11,"threshold":.95},"vignette":.22,"far":2500,"env":.9},
 "character":{"position":[0,-.5,0],"rotation":[0,-24,0],"colors":{"all":"#E6ECF6"}},"bindings":{"hand":{"joint":"RightWrist"}},
 "actors":[{"id":f"t{i+1}","binding":f"target-{i+1}","offset":[0,-2.2,0],"standing":True,"scale":.70,"visible":[0,1.745],"colors":{"all":"#04070C"},"pose":{"LeftShoulder":[0,0,-40-6*i],"RightShoulder":[0,0,52-5*i],"LeftElbow":[24,0,0],"RightElbow":[18,0,0],"LeftHip":[8,0,-12],"RightHip":[-14,0,12],"LeftKnee":[-20,0,0],"RightKnee":[-30,0,0]},"idle":{"LeftShoulder":[[0,0,1],9,.8,i],"RightShoulder":[[0,0,1],9,.7,i*1.7],"LeftHip":[[1,0,0],10,.6,i],"RightHip":[[1,0,0],10,.6,i+2]}} for i in range(5)],
 "views":{"player":{"eye":[0,8,24],"target":[14,8,-26],"fov":65},"side":{"eye":[-60,12,-10],"target":[10,12,-26],"fov":60},"threequarter":{"eye":[50,24,44],"target":[8,12,-26],"fov":55}}}
f.save()
clip({"id":"moon-cast","title":"Call it up, follow it over, let the arm down","rig":"r15","durationSeconds":6.4,"keys":[
 K(0,"calling",{**body(-3,-8,0,.10,0,-4,-8,8,-12),**arms([8,0,-34],28,[92,0,52],6),**legs(10,-10)}),
 K(.6,"hold the hand out",{**body(-4,-12,0,.12,0,-5,-10,12,-14),**arms([10,0,-36],32,[104,0,48],8),**legs(12,-12)}),
 K(1.66,"close",{**body(-6,-10,0,.14,0,-7,-8,16,-10),**arms([14,0,-38],36,[112,0,40],16),**legs(13,-13)}),
 K(1.80,"flinch",{**body(6,-6,0,.3,.2,8,-4,8,-4),**arms([30,0,-30],56,[70,0,34],56),**legs(18,-14,-20)},ease="ease-out"),
 K(2.9,"follow it",{**body(-6,6,0,.12,0,-8,10,22,22),**arms([8,0,-30],22,[36,0,36],28),**legs(10,-10)}),
 K(4.6,"watch the tail",{**body(-4,16,0,.10,0,-4,12,14,26),**arms([6,0,-24],18,[14,0,26],20),**legs(8,-8)}),
 K(6.2,"still",{**body(0,14,0,.06,0,0,8,2,18),**arms([4,0,-18],12,[6,0,20],14),**legs(6,-6)})]})
