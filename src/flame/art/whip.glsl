// One fat painted stroke swung most of the way round a circle: bright torn head, streaked body, tail that comes apart. Spin a few on tilted planes for a storm of blows.
uniform float sweep; // = 0.72
uniform float thick; // = 0.26
uniform float torn; // = 0.6
float ink(vec2 uv, vec2 p){ vec2 q=polar(p); float t=q.y/sweep; float on=step(t,1.); t=min(t,1.); float w=thick*pow(t,.62)*sqrt(smoothstep(1.,.86,t))+.002; float R=.70+.10*(t-1.)*(1.-t)*2.; float x=(q.x-R)/w;
  float n=fbm(vec2(q.y*5.+q.x*2.,q.x*6.)), s=fbm(vec2(q.x*26.+n*2.2,q.y*3.4)), r=ridged(vec2(q.x*15.+n*1.4,q.y*2.6),0.,4);
  float rag=torn*(1.15-.75*t)*(fbm(vec2(q.x*20.+3.,q.y*5.))+.32)+torn*.35*(1.-t)*r; float d=1.-abs(x)-rag; float body=cut(d,0.)*on;
  float v=body*(.20+.18*cut(s+.45*r,.30)+.18*cut(s+.5*r,.50)+.16*cut(s+.45*r,.68)); v+=body*(.95*exp(-pow((x-.42)*2.2,2.))*t*t+.35*cut(r+.3*t,.86)*t); v+=body*cut(.13-d,0.)*step(0.,x)*.6*t;
  for(int i=0;i<9;i++){ float f=float(i); float rr=R+(hash(f*2.3)-.5)*thick*3.0; float a0=hash(f*5.1)*sweep*.5,a1=a0+sweep*(.2+.4*hash(f*9.)); v+=line(q.x-rr-.015*n,.003+.007*hash(f))*smoothstep(a0,a0+.08,q.y)*smoothstep(a1,a1-.03,q.y)*.75; }
  return v*disc(p); }
