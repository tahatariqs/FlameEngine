// One ivory plate of a creature's belly or jaw, drawn in ink: warm bone, cool shadow at the sides, a curved black seam, cracks and pen strokes. U runs from the front of a plate to the edge that laps over the next, V goes round the body. For a bellySkin.
// wraps: solid
uniform float cracks; // = 0.6
uniform float hatch; // = 0.6
uniform float sea; // = 0.0
vec4 paint(vec2 uv, vec2 p){
  float bow=.05*(1.-pow(abs(p.y),2.)); float u=uv.x+bow-.05, side=abs(p.y); float w=fbm(vec2(uv.x*3.,uv.y*6.)), fine=fbm(vec2(uv.x*9.,uv.y*26.));
  vec3 cool=vec3(.52,.55,.70), mid=vec3(.80,.79,.82), bone=vec3(.965,.935,.87), lite=vec3(1.,.99,.95), inkc=vec3(.03,.035,.07);
  float v=.42+.55*smoothstep(.0,.55,u)+.16*w-1.05*smoothstep(.52,1.02,side+.05*w)-.35*smoothstep(.90,.99,u);
  vec3 c=mix(cool,mid,cut(v,.22)); c=mix(c,bone,cut(v,.44)); c=mix(c,lite,cut(v+.10*fine,.86));
  float seam=max(cut(u,.962+.010*fine),1.-cut(uv.x,.018));
  float pen=0.; for(int i=0;i<26;i++){ float k=float(i), y=hash(k+3.)*1.0, len=.10+.42*pow(hash(k+11.),2.), root=.95; float t=(root-u)/len; float width=.0065*(1.-t)*(.5+hash(k+5.)); pen=max(pen,step(0.,t)*step(t,1.)*(1.-smoothstep(width*.5,width,abs(uv.y-y-.03*sin(t*3.+k))))); }
  float cr=0.; vec2 id; float e=cells(vec2(uv.x*2.2+.4*w,uv.y*4.6+.5*fine),id); cr=(1.-smoothstep(.0,.045,e))*step(.45,hash(id+2.))*smoothstep(.1,.5,fbm(uv*vec2(4.,7.)+3.)+.32);
  c=mix(c,inkc,clamp(max(seam,max(hatch*1.3*pen,cracks*1.2*cr)),0.,1.)); float l=dot(c,vec3(.33)); vec3 wet=mix(mix(vec3(.02,.07,.17),vec3(.10,.36,.60),smoothstep(.05,.62,l)),vec3(.70,.95,1.),smoothstep(.55,1.3,l)); return vec4(mix(c,wet,sea),1.); }
