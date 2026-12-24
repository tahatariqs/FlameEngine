// One billow of painted fire for a flipbook: it swells, rolls, tears open and cools into coloured smoke. The palette runs from smoke to white hot.
uniform float reach; // = 1.0
float roll(vec2 q,float t,out vec2 w){ w=vec2(fbm(q*1.5+vec2(3.1,-t*1.3),0.,4),fbm(q*1.5+vec2(8.7,-t*1.6),0.,4)); return fbm(q*1.9+w*1.35+vec2(0.,-t*2.1),0.,5); }
vec4 paint(vec2 uv, vec2 p){
  float t=T, grow=mix(.50,.86,pow(t,.45))*reach; vec2 q=p/grow+vec2(.10*sin(t*3.+SEED),-.10*t), w; float n=roll(q,t,w), r=length(q*vec2(1.,.96));
  float lob=0.; for(int i=0;i<7;i++){ float f=float(i),a=TAU*(f/7.+.09*hash(f*3.3)); vec2 c=vec2(cos(a),sin(a))*(.42+.16*hash(f*5.1)); lob=max(lob,1.-length(q-c)/(.40+.20*hash(f*7.7))); }
  float dens=max(min(1.02-r*1.10,.74-.25*t),lob*.85)+.80*n-.10-1.9*max(r-.92,0.); float hole=.02+1.15*pow(t,1.6)+.30*t*(fbm(q*3.4+w*2.-t,0.,4)); float body=dens-hole; if(body<-.05)return vec4(0);
  float ridge=1.-abs(noise(q*2.6+w*2.4-vec2(0,t*2.4))*1.3); float heat=1.12-1.35*t+.62*body+.30*(ridge-.6)-.45*r*(1.-.3*t)+.35*n;
  float v=.10+.13*cut(heat,.14)+.15*cut(heat,.30)+.16*cut(heat+.10*ridge,.46)+.17*cut(heat+.12*ridge,.64)+.16*cut(heat+.10*n,.86)+.16*cut(heat,1.08); v+=.05*(ridge-.5); // flat painted tones that still roll
  float a=smoothstep(-.01,.035,body)*mix(1.,.80,smoothstep(.30,.05,heat))*(1.-smoothstep(.80,1.,t)); return vec4(ramp(v),a*smoothstep(1.,.90,max(abs(p.x),abs(p.y)))); }
