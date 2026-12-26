// Blood that is flung: heavy wet ropes that run together and tear into beads, dark inside, with a hard wet light along their back. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float ropes; // = 5.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1.; float w=fbm(vec2(u*5.,y*1.3),5.,4); float f=0., gx=0., best=0.; 
  for(int i=0;i<int(ropes);i++){ float k=float(i); float h=hash(k*5.1+2.), c=(k+.5)/ropes*1.5-.75; c+=.20*sin(TAU*(u*floor(1.+2.*h)+hash(k*3.)))+.18*(noise(vec2(u*8.,k*4.),8.)-.5); float t=(i==0?.24:.07+.12*h); if(i==0)c=.18*sin(TAU*u)+.10*w; t*=.55+.9*noise(vec2(u*11.+k,k*2.),11.); float cut_=smoothstep(eat*.95-.16,eat*.95+.10,noise(vec2(u*9.,k*7.3+1.),9.)+(i==0?.42:.26)); t*=cut_; float q=t*t/(pow(y-c,2.)+.0012); f+=q; if(q>best){best=q; gx=(y-c)/max(t,.02);} }
  for(int i=0;i<16;i++){ float k=float(i); vec2 c=vec2(hash(k*3.7),hash(k*9.1)*1.8-.9); vec2 e=vec2((fract(u-c.x+.5)-.5)*4.,y-c.y); float r=.016+.045*pow(hash(k*1.7),3.); float q=r*r/(dot(e*vec2(.6,1.),e*vec2(.6,1.))+.0006); f+=q*1.1; if(q>best){best=q; gx=e.y/r;} }
  float in_=smoothstep(.92,1.08,f); float rim=smoothstep(1.9,1.0,f); float shine=smoothstep(.16,.04,abs(gx+.42+.2*(w-.5)))*step(.42,noise(vec2(u*17.,floor(y*3.)),17.)); float x=.30+.16*w+.14*smoothstep(1.4,3.5,f)-.20*rim; x=mix(x,.60,smoothstep(.5,.0,abs(gx-.45))*.5); x=mix(x,.97,shine);
  return vec4(ramp(clamp(x,.03,1.)),in_*smoothstep(1.,.96,abs(y))); }
