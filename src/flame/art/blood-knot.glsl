// Where threads bite into something: a wet knot, roots that crawl outward, fine strings between them.
uniform float arms; // = 11.0
vec4 paint(vec2 uv, vec2 p){
  vec2 q=polar(p); float an=q.y,r=q.x; float n=fbm(p*3.+3.),w=fbm(vec2(an*9.,r*2.),9.,3); float a=0.,v=0.;
  float x=(an+.05*w*r*2.)*arms; float id=floor(x),f=fract(x)-.5; float h=hash(id*3.3),L=.42+.52*h; float bend=.32*sin(r*7.+h*20.)*r; float wide=(.20*(1.-smoothstep(0.,L,r))+.012)*(1.+.5*n); float d=abs(f+bend)*r*TAU/arms; float arm=smoothstep(wide*.55,wide*.35,d)*step(r,L);
  a=max(a,arm); v=max(v,arm*(.30+.25*n)+smoothstep(wide*.22,0.,abs((f+bend)*r*TAU/arms-wide*.12))*.5*step(r,L)*smoothstep(-.1,.4,w));
  for(int i=0;i<4;i++){ float R=.24+.17*float(i)+.05*sin(an*TAU*arms*.5+float(i)); float l=line(r-R+.05*abs(f)*2.,.010); a=max(a,l*step(R,L+.1)); v=max(v,l*.45*step(R,L+.1)); }
  float core=.20+.07*n; float body=smoothstep(core,core-.02,r); vec2 e=p-vec2(-.05,.07); v=mix(v,.26+.26*smoothstep(core,0.,r)+.5*smoothstep(.055,.02,length(e))+.12*n,body); a=max(a,body);
  return vec4(ramp(clamp(v,0.,1.)),a*disc(p)); }
