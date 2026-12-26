// Living darkness: a black body with torn, licking edges, a thin burning rim of colour and faint folds inside. Needs alpha, because it takes light away. For a river, a trail or a strand.
// wraps: u
uniform float eat; // = 0.1
uniform float tongues; // = 7.0
vec4 paint(vec2 uv, vec2 p){
  float u=uv.x,y=uv.y*2.-1.,d=abs(y),side=y<0.?1.:0.; float w=fbm(vec2(u*5.,y*2.),5.,4),n=fbm(vec2(u*18.,y*7.),18.,3); float top=.30+.16*w; for(int j=0;j<2;j++){ float f=float(j),N=floor(tongues*(1.+f)); float x=u*N+side*.4+f*.3+1.1*pow(d,1.4)+.5*w; float id=mod(floor(x),N),q=fract(x),h=hash(id*4.1+f*3.+side*13.); top=max(top,.30+(.62-.2*f)*h*pow(1.-abs(q-.35)/(q<.35?.35:.65),1.6)); }
  float s=top-d-eat*(.8*ridged(vec2(u*8.,y*3.),8.,4)+.45*n); float in_=smoothstep(-.004,.014,s), rim=smoothstep(.10,.012,s)*in_; float fold=cut(ridged(vec2(u*4.,y*2.6+w),4.,4),.80)*smoothstep(.05,.22,s);
  float x=.03+.10*w; x=mix(x,.40,fold*.75); x=mix(x,mix(.52,.86,cut(n+.4*w,.62)),rim); float glow=.40*pow(max(0.,1.+s*5.),2.)*(1.-in_); return vec4(ramp(mix(x,.45,1.-in_)),max(in_*.97,glow*step(s,0.))*smoothstep(1.,.95,d)); }
