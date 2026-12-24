// A swung blade's path: a white-hot crescent with one razor edge and one torn, trailing edge. The bright rim is on the outside of the arc.
uniform float torn; // = 0.55
uniform float thick; // = 0.42
float ink(vec2 uv, vec2 p){ vec2 c=vec2(0.,-.62); vec2 q=p-c; float r=length(q), a=atan(q.x,q.y)/.74; float t=clamp(1.-a*a,0.,1.); float w=thick*pow(t,1.1); float R=1.42; float d=(R-r)/max(w,1e-3);
  float n=fbm(vec2(a*2.6+r*1.5,r*9.)), s=ridged(vec2(a*1.7,r*13.+n*.8),0.,5); float edge_=d+torn*.55*n*smoothstep(0.,.6,d)+torn*.25*(s-.5);
  float body=cut(d,.0)*cut(1.-edge_,.0); float v=body*(.20+.24*cut(s+.45*(1.-d),.62)+.26*cut(s+.55*(1.-d),.88)); v+=body*(1.15*exp(-d*d*16.)+.35*exp(-d*2.4)*s); v+=.10*exp(-pow((r-R)*9.,2.))*t*cut(r,R);
  for(int i=0;i<8;i++){ float f=float(i); float rr=R-thick*(1.05+.5*hash(f*3.)) *mix(.7,1.,hash(f)); v+=line(r-rr-.02*n,.003+.004*hash(f*5.))*smoothstep(-.2,.4,noise(vec2(a*2.2,f*5.)))*t*.7; }
  return v*edge(p); }
