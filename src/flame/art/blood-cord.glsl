// wraps: u
// A wet cord of living blood, made to run along a strand: fibres twisted round each other, soft beads where it gathers, a wet light on top. The colour is painted, the opacity is how thick it is there.
uniform float twist; // = 6.0
uniform float beads; // = 3.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1.; float w=fbm(vec2(u*4.,y*.7),4.,4), n=fbm(vec2(u*16.,y*2.2+5.),16.,3);
  float R=.34+.10*noise(vec2(u*5.,3.),5.); for(int i=0;i<int(beads);i++){ float f=float(i),c=hash(f*3.7+1.),d=abs(fract(u-c+.5)-.5); float b=clamp(1.-d/(.05+.05*hash(f*2.3)),0.,1.); R+=(.12+.22*hash(f*5.1))*b*b*(3.-2.*b); }
  R=min(R,.80); y+=.10*noise(vec2(u*4.,8.),4.)*(1.-R); float r=y/R; float inside=1.-abs(r); if(inside<=0.)return vec4(ramp(.12),0.);
  float a=asin(clamp(r,-1.,1.)), round_=cos(a); float fib=0.,edge=0.; for(int j=0;j<2;j++){ float f=float(j); float g=fract((a/PI+.5)*(1.6+f)+u*twist*(1.+f)+.10*w+f*.3); float c=1.-abs(g*2.-1.); fib+=(f<.5?.65:.35)*c; edge=max(edge,(1.-smoothstep(.0,.16,c))*(f<.5?1.:.5)); }
  float lam=.16+.60*clamp(.60*r+.72*round_,0.,1.); float v=lam*(.60+.55*fib)+.07*n; v*=1.-.55*edge;
  float wet=smoothstep(.16,.06,abs(r-.42-.10*fib))*smoothstep(-.10,.25,noise(vec2(u*9.,2.),9.)+.35*fib-.2); float glint=smoothstep(.08,.02,abs(r+.50))*smoothstep(.15,.5,noise(vec2(u*21.,7.),21.));
  float x=.08+.50*v; x=mix(x,.92,.9*wet*round_); x=mix(x,.66,.6*glint); x*=mix(.40,1.,smoothstep(0.,.26,inside)); // dark at both sides, so that it is round
  return vec4(ramp(x),clamp(inside*7.,0.,1.)); }
