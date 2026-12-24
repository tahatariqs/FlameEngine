// A swirl of torn, painted strokes around an empty middle: black holes, portals, vortexes. Spin it, and spin a second one the other way.
uniform float inner; // = 0.46
uniform float outer; // = 0.92
uniform float swirl; // = 2.0
uniform float cover; // = 0.55
uniform float arcs; // = 5.0
float ink(vec2 uv, vec2 p){
  vec2 q=polar(p); float r=q.x, a=q.y+swirl*.12*log(max(r,.02));
  float w=fbm(vec2(a*5.,r*3.),5.,4), w2=fbm(vec2(a*9.+3.,r*7.),9.,3); a+=w*.05; r+=w2*.045;
  float x=(r-inner)/(outer-inner); // 0 at the hole, 1 at the outer rim
  float body=smoothstep(-.02,.05,x)*smoothstep(1.,.25,x);
  // long strokes: slow along the ring, fast across it
  float s1=fbm(vec2(a*7.,r*11.),7.,5), s2=fbm(vec2(a*13.+5.,r*26.+s1*1.5),13.,5), s3=ridged(vec2(a*9.,r*21.+w*3.),9.,4);
  float m=s1*.62+s2*.55+(cover-.5)*.8+(1.-x)*.55-.30;
  float v=0.; v+=.30*cut(m,-.02)+.16*cut(m,.14)+.20*cut(m,.27)+.22*cut(m+.25*(s3-.5),.42);
  v*=.72+.45*s3; v*=body; v+=.35*body*smoothstep(.62,.95,s3)*smoothstep(-.1,.3,m);
  // thin arcs thrown further out, each its own circle and its own stretch of the ring
  for(int i=0;i<int(arcs);i++){ float f=float(i); vec2 c=(vec2(hash(f*3.+1.),hash(f*3.+2.))-.5)*.14; vec2 k=polar(p-c); float rr=mix(inner*1.15,min(outer*1.02,.93),hash(f*7.+5.)); float at=fract(k.y-hash(f*5.+9.)); float len=mix(.12,.42,hash(f*11.+4.));
    float env=smoothstep(0.,.08,at)*smoothstep(len,len*.35,at); float wd=mix(.004,.013,hash(f*13.))*(.4+env); v+=env*(line(k.x-rr-.012*w,wd)*.75+.18*light(abs(k.x-rr),.012)); }
  return v*disc(p*1.02);
}
