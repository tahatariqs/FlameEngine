// One lick of painted fire for a flipbook: a tongue with split tips that leaps up, comes apart and goes out. Root at the bottom; lobes 0 is a single torn wisp. For torches, burning blades and hands, walls of fire.
uniform float split; // = 0.55
uniform float sway; // = 0.5
uniform float lobes; // = 4.0
float tongue(vec2 q,float x0,float w,float tall,float bend,float k){ float h=q.y/tall; if(h<-.02||h>1.)return -1.;
  float c=x0+bend*h*h+sway*.22*h*sin(h*4.6-T*7.+k*2.1+SEED); float r=w*sqrt(smoothstep(-.02,.30,h))*pow(1.-h,.85)*1.45; return (r-abs(q.x-c))/w; }
vec4 paint(vec2 uv, vec2 p){
  float t=T, up=mix(.62,1.,smoothstep(0.,.35,t)); vec2 q=vec2(p.x,uv.y-.03-.10*t*t); q.x+=.16*fbm(vec2(q.x*2.2,q.y*3.-t*2.6),0.,3)*q.y*1.6;
  float d=tongue(q,.0,lobes<.5?.20:.34,.92*up,lobes<.5?.34:.10,0.);
  for(int i=0;i<int(lobes);i++){ float f=float(i),s=f<2.?-1.:1.; float b=(.16+.15*hash(f*3.7))*s; d=max(d,tongue(q,b,.17+.07*hash(f*5.),up*(.40+.34*hash(f*9.1+floor(t*4.))),s*(.10+.26*hash(f*2.2)),f+1.)*.8); }
  float n=fbm(vec2(p.x*3.2,uv.y*3.-t*3.4),0.,4), r=ridged(vec2(p.x*2.6+n*.5,uv.y*2.-t*2.4),0.,4);
  float eat=split*(.18+.95*uv.y)*(.55*r-.18+n*.5)+smoothstep(.35,1.,t)*(.25+1.1*uv.y+.5*n); float body=d-eat; if(body<-.04)return vec4(0);
  float heat=.55*d+.62*(1.-uv.y)-.62*t+.18*n+.10; float v=.16+.20*cut(heat,.26)+.20*cut(heat+.1*n,.50)+.20*cut(heat+.12*n,.74)+.22*cut(heat+.1*r,1.0);
  float a=smoothstep(-.012,.02,body)*smoothstep(1.,.90,t)*smoothstep(0.,.05,uv.y)*edge(p); return vec4(ramp(v),a); }
