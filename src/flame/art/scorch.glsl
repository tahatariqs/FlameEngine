// Ground that something burnt: soot thrown outward in streaks, a crusted middle, and cracks in which it still glows. Lies flat; lay it on with alpha. `glow` = how much of it is still hot.
uniform float glow; // = 0.7
uniform float torn; // = 0.6
vec4 paint(vec2 uv, vec2 p){
  float r=length(p), a=atan(p.y,p.x); vec2 dir=vec2(cos(a),sin(a));
  float n=fbm(p*3.1,0.,5), rays=fbm(dir*3.4+vec2(5.,r*.7),0.,5), thin=ridged(dir*7.5+vec2(r*.5,2.),0.,4);
  float reach=.52+.34*torn*rays+.16*thin*torn; float soot=smoothstep(reach,reach*.42,r+.14*n); 
  soot=max(soot,.55*smoothstep(.97,.45,r)*smoothstep(.62,.95,thin)*torn);
  float crust=smoothstep(.62,.18,r+.20*n); float grain=fbm(p*17.,0.,4);
  float net=ridged(p*3.3+vec2(n*.9,-n*.7),0.,5); float width=mix(.90,.74,crust); float crack=smoothstep(width,width+.10,net)*smoothstep(.66,.22,r+.12*n);
  vec3 C=mix(vec3(.050,.040,.040),vec3(.016,.013,.014),crust)*(1.+.8*grain);
  float hot=crack*glow*(.55+.7*fbm(p*2.3+T,0.,3)); C=mix(C,ramp(.35),smoothstep(.05,.25,hot)); C=mix(C,ramp(.62),smoothstep(.25,.5,hot)); C=mix(C,ramp(.95),smoothstep(.55,.85,hot));
  return vec4(C,clamp(max(soot*.93,crack*glow*step(.05,hot)),0.,1.)*smoothstep(1.,.93,r)); }
