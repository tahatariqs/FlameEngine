// A rotor that turns too fast to see: each blade is a soft fan as long as a picture of film is open, darker toward its tip, over a haze of all of them.
uniform float blades; // = 4.0
uniform float open;   // = 0.5
vec4 paint(vec2 uv, vec2 p){
  float r=length(p), a=atan(p.y,p.x)/6.2831853*blades+SEED*.13, k=fract(a), n=floor(a);
  float fan=smoothstep(0.,.05,k)*smoothstep(open+.10,open*.35,k);
  float inside=smoothstep(.985,.965,r)*smoothstep(.05,.09,r);
  float edge=smoothstep(.90,.965,r)*smoothstep(.985,.97,r);
  float grain=.88+.12*fbm(vec2(r*22.,n*3.+SEED),99.,3);
  float hub=smoothstep(.10,.07,r);
  float al=inside*(.10+.46*fan*grain*mix(1.15,.75,r))+edge*.16;
  vec3 c=mix(ramp(.15),ramp(.75),edge*.7+fan*.10+.10*grain);
  return vec4(mix(c,ramp(.05),hub), max(al, hub*.9)); }
