// A star of light with long needles: the first spark, the hit, a glint. Skewed on purpose, so it never looks like a stock flare.
uniform float reach; // = 0.94
uniform float skew; // = 0.12
uniform float small; // = 0.5
float ray(vec2 p,float a,float len,float w){ p*=turn(a); float t=abs(p.x)/len; return exp(-abs(p.y)/(w*pow(max(1.-t,0.),1.6)+1e-4))*smoothstep(1.,.0,t); }
float ink(vec2 uv, vec2 p){
  float r=length(p); float v=1.5*ray(p,PI*.5+skew,reach,.016)+1.3*ray(p,skew*.6,reach*.72,.013)+small*(.8*ray(p,PI*.25+skew*2.,reach*.42,.010)+.8*ray(p,-PI*.25+skew,reach*.36,.010));
  for(int i=0;i<7;i++){ float f=float(i); v+=small*.35*ray(p,PI*hash(f*3.+1.),reach*(.15+.35*hash(f*5.)),.006); }
  v+=1.6*exp(-r/.045)+.55*exp(-r/.13)+.16*exp(-r/.34); float w=fbm(p*3.); v*=.9+.25*w; return v*disc(p);
}
