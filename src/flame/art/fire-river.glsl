// wraps: u
// Fire that streams, made to run along a river or a strand: a hot middle, tongues that leave it on both sides and lean back, darker folds inside. `eat` tears it from the thin places inward, so a few of these after each other are fire that dies.
uniform float tongues; // = 5.0
uniform float eat; // = 0.15
uniform float fat; // = 0.34
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x, y=uv.y*2.-1., side=y<0.?1.:0.; float w=fbm(vec2(u*4.,y*1.6),4.,4), n=fbm(vec2(u*10.,y*5.+3.),10.,3); float d=abs(y+.10*noise(vec2(u*3.,2.),3.));
  float top=0.,flick=0.; for(int j=0;j<3;j++){ float f=float(j),N=floor(tongues*(1.+.7*f)+.5); float x=(u+(.13+.05*f)*pow(d,1.5)+.035*w)*N+f*.37+side*.51; float id=mod(floor(x),N),q=fract(x),h=hash(id*3.1+f*11.+side*23.),tip=.22+.30*hash(id*7.7+f+side*5.); float k=1.-abs(q-tip)/(q<tip?tip:1.-tip); float peak=fat*(.75+.35*hash(id*2.9+f))+(.97-fat)*(1.-.22*f)*(.35+.65*h)*pow(k,1.9); if(peak>top){top=peak;flick=k;} }
  float r=ridged(vec2(u*6.,y*2.6+1.+w),6.,4), s=ridged(vec2(u*3.,y*3.4+7.),3.,4); float bite=eat*(.95*r+.45*n+.35*smoothstep(.0,.8,d)); float body=top-d-bite*1.05+.03; float in_=clamp(1.-d/max(top,.05),0.,1.);
  float heat=in_*1.05+.26*w+.22*(s-.5)-.55*eat*(r-.2)-.18*eat; float fold=cut(ridged(vec2(u*5.,y*2.2+w*1.4+4.),5.,3),.74);
  float x=.10+.17*cut(heat+.05*n,.10)+.17*cut(heat,.27)+.17*cut(heat+.10*n,.45)+.17*cut(heat,.63)+.20*cut(heat+.08*n,.82); x-=.13*fold*step(.3,heat)*step(heat,.95);
  float on=smoothstep(-.004,.016,body); for(int i=0;i<9;i++){ float f=float(i); vec2 c=vec2(hash(f*3.3+eat*7.),.62+.34*hash(f*8.1)); vec2 e=vec2((fract(u-c.x+.5)-.5)*2.6,d-c.y); if((hash(f*1.9)<.5)==(side>.5)){ float b=step(length(e),.012+.020*hash(f*5.5)); on=max(on,b); x=mix(x,.62,b); } } // chips torn off the tips
  return vec4(ramp(clamp(x,0.,1.)),on*smoothstep(1.,.97,abs(y))); }
