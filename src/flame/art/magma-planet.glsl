// The skin of a huge dying moon or planet: dark marbled rock, streaked bands, craters, and glowing cracks. Meant for a ball or a split-solid.
// wraps: solid-u
uniform float bands; // = 0.6
uniform float veins; // = 0.7
uniform float craters; // = 1.0
float ink(vec2 uv, vec2 p){
  vec2 q=vec2(uv.x*6.,uv.y*3.2); float w=fbm(q*1.1,6.*1.1,5); vec2 r=vec2(uv.x*10.,uv.y*9.-uv.x*0.+w*1.4);
  float s=fbm(vec2(r.x*.5+w*.6,r.y*1.3),5.,6), m=ridged(vec2(uv.x*8.+w*.5,uv.y*5.+w),8.,5), fine=fbm(vec2(uv.x*40.,uv.y*22.),40.,4);
  float v=.30+.42*bands*s+.20*(m-.5)+.10*fine; v=.13+.42*smoothstep(.08,.55,v)+.12*cut(v,.33)+.09*cut(v,.45)-.10*cut(-v,-.20)+.10*fine;
  float cr=0.; for(int i=0;i<3;i++){ float k=5.+float(i)*6.; vec2 g=vec2(uv.x*k*2.,uv.y*k)+float(i)*3.7, id=floor(g); vec2 a=vec2(mod(id.x,k*2.),id.y); vec2 f=fract(g)-.5-(hash2(a)-.5)*.5; float R=.12+.22*hash(a+3.); float d=length(f+.02*noise(f*9.))/R; float on=step(.80,hash(a+7.))*craters; cr+=on*(.22*band(d,1.,.10)*(.6+.8*step(f.y,0.))-.12*smoothstep(1.,.5,d)); }
  v+=cr; vec2 cw=vec2(uv.x*7.+.30*w,uv.y*4.+.35*fbm(vec2(uv.x*14.,uv.y*9.),14.,4)); float c1=ridged(cw,7.,2), zone=smoothstep(-.10,.25,noise(vec2(uv.x*4.,uv.y*2.5+5.),4.)); v+=veins*zone*(.75*smoothstep(.90,.985,c1)+.16*smoothstep(.80,.98,c1));
  return clamp(v,.015,1.4); }
