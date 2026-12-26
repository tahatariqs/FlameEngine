// Water that is swung through the air as a woodblock artist cuts it: a blue body with long hand-drawn lines, white crests that curl off both sides, foam and flung drops. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float crests; // = 5.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1., side=y<0.?1.:0., d=abs(y); float w1=fbm(vec2(u*4.,y*1.4),4.,4), n=fbm(vec2(u*14.,y*6.),14.,3); float body=.42+.10*w1, foam=0., crest=0.;
  for(int j=0;j<2;j++){ float f=float(j),N=floor(crests*(1.+f)); float x=u*N+side*.5+.33*f+.30*w1-.9*pow(d,1.7); float id=mod(floor(x),N), q=fract(x), h=hash(id*3.3+f*7.+side*19.); float top=.40+(.50-.18*f)*h*pow(q,1.5)*(1.-smoothstep(.86,1.,q)*.9); if(top>body){ body=top; crest=smoothstep(.45,.95,q)*h; }
    for(int m=0;m<4;m++){ float g=float(m), r=(.050-.010*g)*(.45+.8*h)*(1.-.5*eat); vec2 c=vec2((q-(.74-.13*g))/N*5.2,d-(.36+(.50-.18*f)*h*pow(.80-.12*g,1.5)+.05*g*h)); foam=max(foam,step(length(c),r)*step(.22,h)); } }
  float gone=eat*1.25*(.75*ridged(vec2(u*7.,y*3.+2.),7.,4)+.55*n+.25*d); float in_=cut(body-gone-d,0.); foam*=step(eat,.75);
  float l=y*8.+1.5*w1+1.3*noise(vec2(u*3.,y*1.2+3.),3.); float line_=smoothstep(.30,.12,abs(fract(l)-.5)*mix(1.,2.4,hash(mod(floor(l),16.)))); line_*=smoothstep(.25,.5,noise(vec2(u*9.,floor(l)*3.1),9.)+.25);
  float edge=smoothstep(.10,.0,body-gone-d); float x=.30+.26*cut(w1+.25*n,.48)+.12*(1.-d); x=mix(x,.80,line_*.85); x=mix(x,1.,max(edge,crest*.55*step(.32,d))); x=mix(x,.16,cut(ridged(vec2(u*5.,y*2.4+6.),5.,3),.83)*(1.-edge)); x=mix(x,1.,foam*(1.-in_));
  return vec4(ramp(clamp(x,0.,1.)),max(in_*mix(.96,.90,d),foam)*smoothstep(1.,.97,d)); }
