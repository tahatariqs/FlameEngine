// An eye that looks out of the dark: burning iris drawn in fibres, slit pupil, a wet rim of light, veins that run out into nothing. Put it behind a tear and let it move a little.
uniform float slit; // = 0.16
uniform float veins_; // = 1.0
uniform float heat; // = 1.0  (under 1 the iris keeps its colour, only the fibres at the pupil are white)
vec4 paint(vec2 uv, vec2 p){
  vec2 q=polar(p); float r=q.x,a=q.y; float n=fbm(vec2(a*10.,r*3.),10.,4); float iris=.56+.012*n; float in_=smoothstep(iris+.01,iris-.01,r);
  float fib=ridged(vec2(a*46.,r*2.2+n*.6),46.,4), fib2=fbm(vec2(a*90.,r*7.),90.,3); float s=slit*(1.-pow(min(1.,abs(p.y)/.50),2.2)); float pupil=smoothstep(.012,-.012,abs(p.x)-s-.01*n);
  float v=.34+.38*fib+.18*fib2+.30*band(r,.30,.10)-.42*band(r,iris,.09)+.45*smoothstep(.10,.0,abs(p.x)-s)*step(0.,abs(p.x)-s)*smoothstep(.5,.2,abs(p.y));
  v=mix(v*heat,v,smoothstep(.13,.0,abs(p.x)-s)*smoothstep(.5,.2,abs(p.y))); v*=1.-pupil; float gl=smoothstep(.055,.03,length((p-vec2(-.17,.22))*vec2(1.,.72)))+.6*smoothstep(.03,.015,length(p-vec2(.16,-.20))); v=max(v,gl);
  float ringA=band(r,iris+.015,.014); float out_=0.; for(int i=0;i<18;i++){ float f=float(i); float at=(f+hash(f)*.7)/18.; float d=abs(fract(a-at-.035*noise(vec2(r*7.,f))-.02*noise(vec2(r*19.,f+3.))+.5)-.5)*r*TAU; float reach=mix(.68,.97,hash(f*3.)); out_=max(out_,smoothstep(.030*(1.-r)+.006,.0,d)*smoothstep(reach,reach-.2,r)*step(iris,r)); }
  float halo=.5*pow(max(0.,1.-abs(r-iris)/.40),3.)*step(iris,r); float w=max(v*in_,max(ringA*.95,max(out_*.62*veins_,halo*.5))); float A=max(in_,max(ringA,max(out_*.9*veins_,halo))); return vec4(ramp(w),A*disc(p));
}
