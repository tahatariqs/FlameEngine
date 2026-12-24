from lib import *
import numpy as np
cam=np.array([0,5.0,17.0]); C=np.array([15.5,27.0,-62.0]); R=25.5
view=(C-cam)/np.linalg.norm(C-cam); right=np.cross(view,[0,1,0]); right/=np.linalg.norm(right); up=np.cross(right,view)
line=.60*right+.80*up; line/=np.linalg.norm(line); n=np.cross(view,line); n/=np.linalg.norm(n)
if n[0]>0: n=-n     # upper-left half is +n
# the dummy stands on the same plane (through the camera and the moon's middle)
D=np.array([0,0,-5.0]); h=3.0
D[0]=cam[0]-(n[1]*(h-cam[1])+n[2]*(D[2]-cam[2]))/n[0]
r=lambda v,k=2:[round(float(x),k) for x in v]
assert D[0]>-6, D
A0=D+[0,h,0]; far=C+line*(R*1.02)-view*6
f=Fx(id="crimson-eclipse",title="One swing divides a red moon",seed=6613,durationSeconds=6.8,
 request={"prompt":"A small electrified swing cuts an enormous red moon: the stroke, a quiet incision, two solid halves with bright interiors, a matching split figure, then slow rubble.","traits":["delay between the stroke, the seam and the break","black gap between solid halves","same cut direction on the figure and the moon","large shells, pale pink interiors, fast shards"],"keep":["The quiet incision","Matching cut faces"]},
 scene={"firstShape":"A pale swordsman with an arcing red blade","anticipation":"A white crescent crosses the moon and leaves one hairline","mainImpact":"open","quietBefore":"The moon stays whole with only the hairline","aftermath":"Halves crack into shells and shards that drift past the lens"},
 bindings=[bind("root","transform","Floor between caster and figure",required=True),bind("hand","attachment","Caster's sword hand"),bind("blade-tip","transform","Blade tip",parent="hand",offset=[0,-3.2,-5.0]),bind("target","target","The struck figure",required=True,onMissing="fade"),bind("moon","transform","Centre of the moon",parent="root",offset=r(C)),bind("character","rig","Caster")],
 assets=[*BASE,tex("crescent","crescent-slash",1024),tex("surface","crater-map",1024,512,craters=170),tex("inside","cut-marble",1024),tex("limb","rim-ring",512,width=.012,roughness=.1),tex("ring","rim-ring",512,width=.04,roughness=1),
  {**mesh("moon-solid","split-solid",solid="sphere",radius=R,normalX=round(n[0],4),normalY=round(n[1],4),normalZ=round(n[2],4),upperCells=26,lowerCells=26)},
  {**mesh("figure-solid","split-solid",solid="figure",radius=4,normalX=round(n[0],4),normalY=round(n[1],4),normalZ=round(n[2]*.3,4),upperCells=1,lowerCells=1)},mesh("shard","broken-slab",thickness=.3,length=1.5,cuts=8),mesh("shard-b","broken-slab",thickness=.55,length=.9,cuts=6),mesh("blade","gem",height=6.0,radius=.24,sides=6)],
 markers=[{"id":"windup","time":0},{"id":"wide","time":.25},{"id":"slash","time":.55},{"id":"seam","time":1.15},{"id":"open","time":1.95},{"id":"apart","time":2.6},{"id":"close","time":3.65},{"id":"back","time":4.25},{"id":"break","time":4.45},{"id":"near","time":5.05},{"id":"embers","time":5.55},{"id":"clear","time":6.7}])
A=f.add
A("blade","shape","hand","windup","seam",asset="blade",material="Neon",offset=[0,-1.6,-2.5],rotation=[57.4,0,0],size=1,opacity=[["windup",1],["slash+0.3",1],["seam",0]],color="#FF3C72",brightness=[["windup",1.5],["slash",2.4],["seam",1]],importance=9)
A("blade-core","bolt","hand","windup","seam",to="blade-tip",segments=5,roughness=.01,branches=0,variants=2,restrikeRate=20,width=.16,haloWidth=7,haloOpacity=.4,color="#FFF2F6",haloColor="#FF2060",opacity=[["windup",1],["slash+0.3",.9],["seam",0]],importance=7)
A("blade-arcs","bolt","hand","windup","slash+0.3",to="blade-tip",segments=22,roughness=.16,branches=5,branchDepth=2,branchLength=.3,strands=2,variants=6,restrikeRate=22,width=.07,haloWidth=6,haloOpacity=.4,color="#FFD6E4",haloColor="#FF1E5A",opacity=[["windup",1],["slash",.9],["slash+0.3",0]],importance=6)
A("swing-trail","trail","blade-tip","windup","seam",to="hand",asset="crescent",trailSeconds=.22,color=[[0,"#FFFFFF"],[.3,"#FF5A8A"],[1,"#A00828"]],opacity=[[0,.9],[1,0]],widthScale=[[0,1],[1,.6]],blend="additive",brightness=1.5)
f.light("blade-light","hand","windup","seam",[["windup",3.4],["wide",2.4],["slash",5],["seam",0]],22,"#FF3A66",offset=[0,0,-3])
f.light("front-soft","root","windup","clear",[["windup",1.5],["wide",.9],["slash+0.1",2.2],["seam",.9],["open",1.4],["break",1.8],["clear",.8]],26,"#FF9FB4",offset=[-5,6,9])
f.stream("red-motes","root","windup","clear",[["windup",40],["seam",26],["open",50],["break",90],["embers-0.1",110],["clear-1.0",70]],[1.0,2.2],[.3,2.2],[[0,.05],[.2,.22],[1,.03]],[[0,"#FF8AA0"],[1,"#C8102C"]],2.4,emitter={"shape":"Box","size":[44,14,22]},offset=[0,7,-6],rotationDegrees=[0,360])
A("floating-stones","orbit","root","windup","embers",asset="shard-b",material="Basalt",count=26,radiusRange=[6,21],heightJitter=9,sizeRange=[.10,.7],offset=[0,8,-7],angle=[["windup",0,"linear"],["embers",26]],tumble=[15,70],tint=["#5A0A14","#7C101E","#2C0509"],opacity=[["embers-0.4",1],["embers",0]])
A("floor-stroke","card","root","wide","break",asset="ring",blend="additive",offset=[-3,.06,-3],size=[["wide",8],["slash+0.3",30],["break",44]],spin=[["wide",0,"linear"],["break",50]],opacity=[["wide",0],["slash",.7],["seam",.5],["break",0]],color="#FF1E3C",brightness=1.6)
# the stroke
mid=A0*.45+far*.55
def face(z_toward,along):  # rotation that lays a card's length along `along`, facing the camera
    y=-np.array(z_toward); y=-y/np.linalg.norm(y); x=np.array(along)-y*np.dot(along,y); x/=np.linalg.norm(x); z=np.cross(x,y)
    M=np.column_stack([x,y,z]); return [round(float(np.degrees(np.arcsin(np.clip(-M[1,2],-1,1)))),2),round(float(np.degrees(np.arctan2(M[0,2],M[2,2]))),2),round(float(np.degrees(np.arctan2(M[1,0],M[1,1]))),2)]
cen=lambda s:r(A0+(far-A0)*s-view*8)
rot=face(-view,-line)
A("stroke","card","root","slash-0.12",.80,asset="crescent",blend="additive",rotation=rot,move=0 and None or [0,0,0],size=[[0,[4,1.5]],[.14,[20,7]],[.34,[60,18]],[.52,[86,22]],[.80,[104,10]]],opacity=[[0,0],[.05,1],[.5,1],[.80,0]],color=[[0,"#FFFFFF"],[.5,"#FFE6EE"],[.8,"#FF3A66"]],brightness=[[0,2.6],[.4,2.2],[.8,1.2]],offset=r(A0+(far-A0)*.42-view*8+n*3.2),importance=10,flash=True)
f.e["layers"][-1]["move"]=[[0,r((A0-far)*.36)],[.34,[0,0,0]],[.8,r((far-A0)*.10)]]
# `move` is in the card's own frame, so turn the world offsets into it
from math import radians
def euler(x,y,z):
    x,y,z=map(radians,(x,y,z)); cx,sx,cy,sy,cz,sz=np.cos(x),np.sin(x),np.cos(y),np.sin(y),np.cos(z),np.sin(z)
    return np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])@np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])
M=euler(*rot); f.e["layers"][-1]["move"]=[[k[0],r(M.T@np.array(k[1]))] for k in f.e["layers"][-1]["move"]]
for i,(s0,s1,w) in enumerate(((.1,.95,.5),(.35,1.05,.38),(0,.7,.32))):
    a,b=A0+(far-A0)*s0-view*9+n*(-2.0+i*1.6),A0+(far-A0)*s1-view*9+n*(2.2-1.5*i)
    A(f"stroke-fork-{i+1}","bolt","root",f"slash+{.06+.05*i:.2f}",.46,offset=r(a),to=r(b-a),segments=26,roughness=.07,branches=5,branchDepth=2,branchLength=.22,variants=5,restrikeRate=16,width=w,haloWidth=6,haloOpacity=.35,color="#FFC4D6",haloColor="#FF1C54",opacity=[[0,1],[.25,.8],[.46,0]],importance=5)
f.rays("stroke-sparks","target","slash",34,[.25,.6],[10,30],[[0,.3],[.3,1.4],[1,.2]],[[0,"#FFFFFF"],[.4,"#FF5A80"],[1,"#C00A28"]],3,spread=(60,40),rotation=[45,-60,0],offset=[0,3,0],squash=2.8)
# the moon's bright limb is a ring behind its edge, so it goes when the body opens
A("limb","card","moon","windup","open+0.25",asset="limb",blend="additive",faceCamera=True,size=59.5,opacity=[["open",.95],["open+0.25",0]],color="#FF2A48",brightness=2.2)
# one hairline
A("incision","bolt","root","seam-0.12","open+0.5",offset=r(A0-view*1.4),to=r(far-A0-view*6),segments=3,roughness=0,branches=0,variants=1,restrikeRate=0,width=[["seam-0.12",.5],["seam+0.1",.13],["open-0.12",.14],["open+0.06",.8],["open+0.5",.2]],haloWidth=5,haloOpacity=.35,color="#FFD8E2",haloColor="#FF2C5E",opacity=[["seam-0.12",0],["seam",.95],["open-0.12",.8],["open+0.06",1],["open+0.5",0]],importance=8)
# moon and figure
A("moon","fracture","moon","windup",None,asset="moon-solid",material="Basalt",skin="surface",seamSkin="inside",color="#FFFFFF",seamColor=[["open",[1,1,1] and "#FFFFFF"],["back","#FFFFFF"]],holdSeconds=4.46,crackSeconds=0,secondaryDelaySeconds=.05,staggerSeconds=.35,hingeAxis=r(line,4),
 open=[["open-0.02",0],["open+0.18",1.4,"ease-out"],["apart",9.2],["back",12.5],["embers",15]],hinge=[["open",0],["apart",-15],["back",-20],["embers",-24]],seamGlow=[["open",2.6],["open+0.35",1.5],["apart",1.05],["embers",.95]],separate=9.0,speed=[26,70],outward=1,crackDirection=r(-view*44.0),gravity=1.2,drag=.10,spin=[30,110],lifetimeSeconds=[1.25,1.5],fadeFraction=.14,importance=10)
A("figure","fracture","target","windup",None,asset="figure-solid",material="SmoothPlastic",color="#F2D9DC",seamColor="#FFE9EE",holdSeconds=5.1,hingeAxis=r(line,4),offset=[0,3,0],
 open=[["open-0.02",0],["open+0.12",.16],["apart",.62],["close",.95],["back",1.25],["embers",1.6]],hinge=[["open",0],["apart",-8],["close",-16],["back",-20]],seamGlow=[["open",3],["apart",1.3],["close",.95]],speed=[.5,1],gravity=9,drag=.2,floor=-2.4,spin=[8,20],lifetimeSeconds=[.6,.7],importance=9)
f.glow("seam-flash","target","open-0.03",.4,[[0,2],[.07,16],[.4,22]],[[0,1],[.12,.8],[.4,0]],"#FF86A6",1.5,offset=[0,3,1],flash=True)
f.rays("open-rays","target","open",22,[.25,.55],[10,30],[[0,.4],[.3,1.6],[1,.2]],[[0,"#FFFFFF"],[1,"#FF3A66"]],3,spread=(180,70),offset=[0,3,0],squash=2.8)
f.light("moon-light","root","open","embers",[["open",0],["open+0.08",7],["apart",3.4],["back",2.8],["break",4],["embers",1]],60,"#FF6C8C",offset=[7,15,-20])
# rubble that crosses the lens
A("near-shards","debris","root","break+0.05",None,asset="shard",variants=["shard-b"],material="SmoothPlastic",count=46,sizeRange=[.8,4.4],originRadius=9,speed=[24,46],spreadDegrees=38,direction=[-.18,-.02,1],offset=[6,13,-34],gravity=1.5,drag=.05,spin=[40,170],lifetimeSeconds=[1.1,1.6],fadeFraction=.15,skin="inside",tint=["#FFFFFF","#FF9FB6","#C01830"],importance=8)
A("fast-shards","debris","root","break",None,asset="shard-b",material="Basalt",count=60,sizeRange=[.25,1.6],originRadius=14,speed=[20,52],spreadDegrees=75,direction=[-.1,.05,1],offset=[9,18,-38],gravity=2,drag=.08,spin=[60,260],lifetimeSeconds=[1.1,1.7],fadeFraction=.25,tint=["#6E0C1A","#A01428","#E8506E"],importance=6)
f.rays("break-streaks","root","break+0.1",30,[.5,1.0],[14,40],[[0,.6],[.3,2.2],[1,.3]],[[0,"#FFB0C2"],[1,"#D01030"]],2,spread=(60,60),rotation=[0,180,0],offset=[8,15,-28],squash=2.6)
A("caster-pose","pose","character","windup",clip="crimson-cast",importance=8)
A("shot","camera","root","windup","clear",modes=["cinematic"],
 position=[["windup",[-1.2,3.3,4.4]],["wide-0.004",[-1.7,3.4,4.0],"constant"],["wide",r(cam)],["seam",r(cam)],["close-0.004",r(cam-view*-1.6),"constant"],["close",r(D+[-2.6,3.5,9.2])],["back-0.004",r(D+[-1.8,3.4,8.6]),"constant"],["back",[-4.6,4.6,17.5]],["near",[-5.6,4.4,17]],["embers",[-7.6,4.2,16]],["clear",[-8.2,4.3,14.6]]],
 lookAt=[["windup",[-8.6,3.4,.6]],["wide-0.004",[-8.7,3.5,.5],"constant"],["wide",[1.2,8.3,-10]],["seam",[1.2,8.3,-10]],["close-0.004",[1.4,8.6,-10],"constant"],["close",r(D+[.5,3.9,0])],["back-0.004",r(D+[.7,4.0,0]),"constant"],["back",[1.6,8.4,-10]],["near",[.6,8.2,-10]],["embers",[-6.4,5.4,-10]],["clear",[-8.0,4.8,-10]]],
 fov=[["windup",46],["wide-0.004",44,"constant"],["wide",56],["close-0.004",54,"constant"],["close",46],["back-0.004",45,"constant"],["back",58],["embers",50],["clear",46]],shake=[["slash",0],["slash+0.1",.14],["seam",0],["open",0],["open+0.03",.2],["apart",0],["break",.05],["near",.12],["embers",0]])
f.e["quality"]={"low":{"moon":{"pieceLimit":24},"near-shards":{"count":12},"fast-shards":{"count":16},"floating-stones":{"count":8},"stroke-fork-2":{"enabled":False},"stroke-fork-3":{"enabled":False},"break-streaks":{"enabled":False},"red-motes":{"rate":14}}}
f.e["preview"]={"stage":"night","times":[.05,.2,.4,.75,.95,1.55,2.1,2.65,3.4,3.8,4.55,5.15,6.1],"in":0,"out":6.4,
 "set":{"sky":{"top":"#030001","horizon":"#0A0103","ground":"#020001","stars":.10},"key":{"dir":[-.55,.55,.62],"color":"#FFD2D8","strength":.85},"fill":{"sky":"#3A0A14","ground":"#250408"},"rim":{"dir":[.35,.35,-1],"color":"#FF1838","strength":2.0},"floor":{"kind":"mirror","color":"#0A0204","reflect":.42,"gloss":.85,"blur":.006,"y":0},"bloom":{"strength":.13,"threshold":.9},"vignette":.25,"far":900,"env":.5},
 "props":[{"position":[0,.02,-260],"size":[1200,.5,.6],"color":"#8A0A1C","glow":.9}],
 "character":{"position":[-9.0,0,-1],"yaw":-62,"colors":{"all":"#F4DCE0"}},"bindings":{"hand":{"joint":"RightWrist"},"target":{"position":r(D)}},
 "views":{"player":{"eye":[-14,8,14],"target":[2,8,-12],"fov":70},"side":{"eye":[40,9,-4],"target":[0,14,-30],"fov":60},"threequarter":{"eye":[-24,12,16],"target":[4,14,-30],"fov":60}}}
f.save(); print("dummy",D,"n",n,"rot",rot)
clip({"id":"crimson-cast","title":"Low guard, full diagonal cut, long follow-through","rig":"r15","durationSeconds":6.6,"keys":[
 K(0,"coil low",{**body(4,16,0,.36,.1,6,12,2,-22),**arms([40,0,-40],60,[14,0,92],6),**legs(34,-30,-22)}),
 K(.24,"still coiled",{**body(6,22,0,.44,.1,8,16,2,-30),**arms([46,0,-44],66,[2,0,104],8),**legs(38,-32,-26)}),
 K(.62,"cut across",{**body(-4,-24,4,.22,-.5,-6,-34,8,48),**arms([-20,0,-58],24,[128,0,46],6),**legs(30,-34,-14)},ease="ease-out"),
 K(.86,"follow through",{**body(-8,-46,8,.26,-.6,-8,-42,8,74),**arms([-34,0,-52],30,[164,0,70],10),**legs(28,-36,-14)},ease="ease-out"),
 K(1.6,"hold the line",{**body(-6,-42,6,.30,-.6,-6,-36,6,66),**arms([-28,0,-46],28,[156,0,66],14),**legs(28,-34,-16)}),
 K(2.6,"lower the blade",{**body(0,-20,0,.16,-.4,0,-14,8,26),**arms([-6,0,-26],20,[62,0,38],16),**legs(18,-22)}),
 K(4.2,"watch",{**body(-2,-6,0,.10,-.4,-3,0,12,4),**arms([4,0,-20],16,[18,0,24],14),**legs(12,-14)}),
 K(5.2,"shield the face",{**body(-4,4,0,.22,-.2,-4,4,2,0),**arms([20,0,-24],30,[88,0,-6],86),**legs(20,-20)}),
 K(6.3,"stand",{**body(0,0,0,.05,-.2,0,0,6,0),**arms([4,0,-14],12,[6,0,14],12),**legs(6,-6)})]})
