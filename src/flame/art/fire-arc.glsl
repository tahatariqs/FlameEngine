// The fire a burning blade leaves along its cut, made for a trail: u runs from the newest end back, v from the inside of the arc to its outer edge. A hot stroke that throws tongues outward and comes apart from behind.
uniform float tongues; // = 7.0
uniform float torn; // = 0.5
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, v=1.-uv.y; float w=fbm(vec2(u*5.,v*2.5),0.,4), s=fbm(vec2(u*3.,v*17.+w*2.),0.,4), r=ridged(vec2(u*4.+w,v*7.),0.,4);
  float lean=u-(.55*pow(abs(v-.47),1.5))*(1.+.5*w)*7./max(tongues,1.); // the tips trail behind
  float top=0.,bot=1.; for(int j=0;j<2;j++){ float f=float(j); float x=lean*tongues*(1.+.62*f)+f*.37+.35*w; float id=floor(x), q=fract(x); float h=hash(id*3.1+f*11.); float tip=.30+.45*hash(id*7.7+f); 
    float k=1.-abs(q-tip)/(q<tip?tip:1.-tip); top=max(top,(.52+.10*f)+(.46-.12*f)*(.45+.55*h)*pow(k,1.7)); bot=min(bot,.34-.05*f-.30*hash(id*5.3+f*3.)*pow(k,2.1)); }
  float d=min(top-v,(v-bot)); float age=smoothstep(.12,1.,u); float eat=torn*(.10+.55*age)*(r*.9-.22+.5*w)*.55+.30*pow(age,2.4)+.10*age*s; float body=d-eat*.8;
  float core=1.-abs(v-.47)/(.30-.16*u); float heat=.72*core+.35*(1.-u)+.30*s+.12*w-.35*age;
  float x=.06+.22*cut(heat,.08)+.20*cut(heat+.2*r-.1,.34)+.22*cut(heat+.2*s,.62)+.28*cut(heat,.94); x+=.10*cut(s+.4*r,.42)*step(.2,heat);
  float on=smoothstep(-.004,.012,body)*smoothstep(0.,.012,u); // sparks torn off the tips
  for(int i=0;i<10;i++){ float f=float(i); vec2 c=vec2(.25+.7*hash(f*3.3),.62+.36*hash(f*8.1)); vec2 e=(vec2(u,v)-c)*vec2(1.,.42); on=max(on,step(length(e),.004+.010*hash(f*5.5)*(1.-u*.5))); }
  return vec4(ramp(x),on*smoothstep(1.,.94,u)*smoothstep(0.,.015,v)*smoothstep(1.,.985,v)); }
